import json
import os
from google import genai
from google.genai.types import (
    GenerateContentConfig,
    GoogleSearch,
    Tool,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
import hashlib
import sqlite3
import pickle

import langchain
try:
    from langchain.globals import set_llm_cache
except ImportError:
    set_llm_cache = None

from langchain_community.cache import SQLiteCache
from pydantic import BaseModel, Field
from typing import List, Optional, Literal

from .state import AgentState
from .prompts import (
    SYSTEM_PROMPT_ORCHESTRATOR,
    SYSTEM_PROMPT_GATHERER,
    SYSTEM_PROMPT_ACCOUNTANT,
    SYSTEM_PROMPT_DETECTIVE,
    SYSTEM_PROMPT_SKEPTIC,
    SYSTEM_PROMPT_SYNTHESIZER,
    get_current_date_context
)

from .tools import get_financial_metrics, get_comprehensive_financials
from .metrics import compute_all_metrics

# --- Caching Setup ---
# 1. Enable LangChain Caching (for Orchestrator, Accountant, Synthesizer)
if set_llm_cache:
    set_llm_cache(SQLiteCache(database_path=".langchain.db"))
else:
    langchain.llm_cache = SQLiteCache(database_path=".langchain.db")

# 2. Custom Cache for Google GenAI SDK (for Gatherer, Detective, Skeptic)
# Now with TTL support for freshness
CACHE_DB = ".grounding_cache.db"
CACHE_TTL_HOURS = 24  # Default cache expiry time

def _init_cache_table():
    """Initialize cache table with timestamp column for TTL support."""
    try:
        with sqlite3.connect(CACHE_DB) as conn:
            cursor = conn.cursor()
            # Create table with timestamp column
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cache_v2 (
                    key TEXT PRIMARY KEY, 
                    value TEXT,
                    created_at REAL
                )
            """)
            conn.commit()
    except Exception:
        pass

def _get_from_cache(key, max_age_hours=CACHE_TTL_HOURS):
    """
    Retrieve from cache if entry exists and is not expired.
    
    Args:
        key: Cache key
        max_age_hours: Maximum age in hours before entry is considered stale
    
    Returns:
        Cached value if valid, None otherwise
    """
    import time
    try:
        _init_cache_table()
        with sqlite3.connect(CACHE_DB) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value, created_at FROM cache_v2 WHERE key = ?", (key,))
            row = cursor.fetchone()
            if row:
                value, created_at = row
                age_hours = (time.time() - created_at) / 3600
                if age_hours <= max_age_hours:
                    return value
                else:
                    # Entry expired, delete it
                    cursor.execute("DELETE FROM cache_v2 WHERE key = ?", (key,))
                    conn.commit()
                    print(f" [CACHE EXPIRED] Entry was {age_hours:.1f} hours old (max: {max_age_hours}h)")
            return None
    except Exception:
        return None

def _save_to_cache(key, value):
    """Save value to cache with current timestamp."""
    import time
    try:
        _init_cache_table()
        with sqlite3.connect(CACHE_DB) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO cache_v2 (key, value, created_at) VALUES (?, ?, ?)", 
                (key, value, time.time())
            )
            conn.commit()
    except Exception:
        pass

def cleanup_expired_cache(max_age_hours=CACHE_TTL_HOURS):
    """Remove all expired cache entries. Call periodically for maintenance."""
    import time
    try:
        _init_cache_table()
        cutoff = time.time() - (max_age_hours * 3600)
        with sqlite3.connect(CACHE_DB) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cache_v2 WHERE created_at < ?", (cutoff,))
            deleted = cursor.rowcount
            conn.commit()
            if deleted > 0:
                print(f" [CACHE CLEANUP] Removed {deleted} expired entries")
    except Exception:
        pass

# --- Structured Output Models ---

class KillShot(BaseModel):
    trigger_event: str
    probability: str = Field(..., description="e.g. '40%', 'High'")
    impact: str = Field(..., description="e.g. 'Severe', 'Fatal'")
    description: str

class SkepticOutput(BaseModel):
    kill_shots: List[KillShot]

class ThesisInputs(BaseModel):
    founder_voting_power_pct: Optional[float] = Field(None, description="Founder voting power in percent (e.g., 49.9)")
    us_commercial_yoy_growth: Optional[str] = Field(None, description="US Commercial YoY growth (e.g., '>50%')")
    maven_contract_ceiling: Optional[str] = Field(None, description="Maven contract ceiling (e.g., '$1.3B')")

class QualitativeDimension(BaseModel):
    dimension: str = Field(..., description="Durability | Execution | Relevance | Context")
    thesis_label: str = Field(..., description="Short thesis label, e.g. 'Ontology Lock-in'")
    metric_integration: str = Field(..., description="Must include BOTH metric + thesis label together")
    explanation: str = Field(..., description="1 sentence: what the metric implies for terminal value")
    warning: Optional[str] = Field(None, description="Optional warning flag")

class OrchestratorOutput(BaseModel):
    ticker: str
    archetype: str
    strategy_directive: str
    kill_switch_active: bool
    reason_for_stop: Optional[str]
    next_agent: Literal["AGENT_A", "STOP"]

class AccountantOutput(BaseModel):
    Health_Score: int = Field(..., description="0-100 score")
    Forensic_Flags: List[str]
    Valuation_Range: dict

# --- Helpers ---

# --- Helpers ---

def get_llm(thinking=False):
    """
    Returns the LangChain Gemini LLM for standard tasks (no grounding).
    """
    model_kwargs = {}
    if thinking:
        model_kwargs["thinking_config"] = {"thinking_level": "HIGH"}
        
    return ChatGoogleGenerativeAI(
        model="gemini-3-flash-preview",
        temperature=0.1,
        convert_system_message_to_human=True,
        model_kwargs=model_kwargs
    )

def query_grounded_model(system_prompt: str, user_prompt: str, thinking_level="LOW") -> str:
    """
    Uses the native google-genai SDK to perform a grounded search.
    Features LOCAL CACHING with TTL to save costs while ensuring freshness.
    """
    from datetime import datetime
    
    # Include current date in cache key to prevent stale cross-day results
    current_date = datetime.now().strftime("%Y-%m-%d")
    raw_key = f"{current_date}::{system_prompt}::{user_prompt}::{thinking_level}"
    hashed_key = hashlib.sha256(raw_key.encode()).hexdigest()
    
    # Check cache first
    cached_response = _get_from_cache(hashed_key)
    if cached_response:
        print(f" [CACHE HIT] Serving grounded response for query...")
        return cached_response

    client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    
    extra_config = {}
    if thinking_level:
        extra_config["thinking_config"] = {"thinking_level": thinking_level}

    # Retry logic with exponential backoff
    import time
    max_retries = 3
    base_delay = 1.0  # seconds
    
    last_error = None
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=[
                    {"role": "user", "parts": [{"text": system_prompt + "\n\n" + user_prompt}]}
                ],
                config=GenerateContentConfig(
                    tools=[Tool(google_search=GoogleSearch())],
                    temperature=0.1,
                    **extra_config
                )
            )
            
            # Save to cache
            if response.text:
                _save_to_cache(hashed_key, response.text)
                
            return response.text
            
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)  # 1s, 2s, 4s
                print(f" [RETRY] Attempt {attempt + 1} failed: {str(e)[:50]}... Retrying in {delay}s")
                time.sleep(delay)
            else:
                print(f" [ERROR] All {max_retries} attempts failed for grounded query")
    
    # Return error message instead of crashing
    return f"[GROUNDING ERROR] Failed after {max_retries} attempts: {str(last_error)}"

# --- Node Implementations ---

def orchestrator_node(state: AgentState):
    llm = get_llm().with_structured_output(OrchestratorOutput)
    
    content = f"Analyze Ticker: {state['ticker']}"
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT_ORCHESTRATOR),
        HumanMessage(content=content)
    ]
    
    result = llm.invoke(messages)
    
    return {
        "archetype": result.archetype,
        "strategy_directive": result.strategy_directive,  # Now passed to downstream agents
        "kill_switch_active": result.kill_switch_active,
        "reason_for_stop": result.reason_for_stop,
        "next_agent": result.next_agent
    }

def gatherer_node(state: AgentState):
    # Gatherer uses COMPREHENSIVE multi-year financial data + Grounding for 10-K/Risks
    
    # Fetch comprehensive financials (income stmt, balance sheet, cash flow)
    comprehensive_data = get_comprehensive_financials(state['ticker'])
    
    # Format a summary for the grounding query
    data_summary = {
        "ticker": comprehensive_data.get("ticker"),
        "info": comprehensive_data.get("info", {}),
        "income_dates": comprehensive_data.get("income_statement", {}).get("_dates", []),
        "revenue_trend": comprehensive_data.get("income_statement", {}).get("Total Revenue", []),
        "net_income_trend": comprehensive_data.get("income_statement", {}).get("Net Income", []),
        "cash_position": comprehensive_data.get("balance_sheet", {}).get("Cash And Cash Equivalents", []),
        "total_debt": comprehensive_data.get("balance_sheet", {}).get("Total Debt", []),
        "ocf_trend": comprehensive_data.get("cash_flow", {}).get("Operating Cash Flow", []),
        "errors": comprehensive_data.get("errors", [])
    }
    
    current_date = get_current_date_context()
    
    content = f"""
    TICKER: {state['ticker']}
    {current_date}
    
    COMPREHENSIVE FINANCIAL DATA (5-year yfinance source):
    {json.dumps(data_summary, indent=2, default=str)}
    
    GOAL: Use Google Grounding to find the latest 10-K/10-Q details, Segment Data, and Risk Factors.
    
    Extract the data according to your SYSTEM_PROMPT.
    """
    
    # Use native grounding - Low thinking is fine for gathering facts
    response_text = query_grounded_model(SYSTEM_PROMPT_GATHERER, content, thinking_level="LOW")
    
    # Check data quality - errors list indicates problems
    errors = comprehensive_data.get("errors", [])
    data_quality_ok = len(errors) < 2  # Allow 1 minor error
    
    return {
        "financial_data": {
            "raw_text": response_text, 
            "structured": comprehensive_data
        },
        "data_quality_ok": data_quality_ok
    }

def accountant_node(state: AgentState):
    # Accountant now receives PRE-COMPUTED metrics for accuracy
    # LLM focuses on narrative synthesis, not math
    
    financial_data = state.get('financial_data', {})
    structured = financial_data.get('structured', {})
    
    # COMPUTE METRICS PROGRAMMATICALLY
    computed_metrics = compute_all_metrics(structured)
    
    llm = get_llm(thinking=True).with_structured_output(AccountantOutput)
    
    content = f"""
    ARCHETYPE: {state.get('archetype')}
    
    === PRE-COMPUTED METRICS (Python-computed, verified) ===
    Revenue Growth YoY: {computed_metrics.get('revenue_growth_yoy')}%
    EBITDA Margin: {computed_metrics.get('ebitda_margin')}%
    Rule of 40 Score: {computed_metrics.get('rule_of_40')}
    ROIC: {computed_metrics.get('roic')}%
    Altman Z-Score: {computed_metrics.get('altman_z')}
    Cash Runway (months): {computed_metrics.get('cash_runway_months')}
    Accruals Analysis: {computed_metrics.get('accruals')}
    
    === RAW FINANCIAL DATA ===
    {json.dumps(financial_data, default=str)[:3000]}
    
    INSTRUCTIONS:
    - Use the pre-computed metrics above for your analysis (they are verified).
    - Focus on INTERPRETING the numbers, not recalculating them.
    - Identify forensic flags and valuation scenarios based on the data.
    """
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT_ACCOUNTANT),
        HumanMessage(content=content)
    ]
    
    try:
        result = llm.invoke(messages)
        
        # Check for extreme distress - trigger kill switch if Z-Score < 0.5
        altman_z = computed_metrics.get("altman_z", {})
        z_score = altman_z.get("z_score") if isinstance(altman_z, dict) else None
        extreme_distress = z_score is not None and z_score < 0.5
        
        output = {
            "health_score": result.Health_Score,
            "forensic_flags": result.Forensic_Flags,
            "valuation_range": result.Valuation_Range,
            "computed_metrics": computed_metrics
        }

        # --- Growth drivers (UI cards) ---
        drivers = []
        try:
            roic = computed_metrics.get("roic")
            rule40 = computed_metrics.get("rule_of_40")
            rev = computed_metrics.get("revenue_growth_yoy")
            ebitda_m = computed_metrics.get("ebitda_margin")
            gm = computed_metrics.get("gross_margin_pct")

            def fmt_pct(v, decimals=1):
                try:
                    return f"{float(v):.{decimals}f}%"
                except Exception:
                    return "N/A"

            def fmt_num(v, decimals=1):
                try:
                    return f"{float(v):.{decimals}f}"
                except Exception:
                    return "N/A"

            if isinstance(rule40, (int, float)) and rule40 >= 40:
                drivers.append({
                    "title": "Rule of 40 Exceeded",
                    "metric": f"Rule of 40: {fmt_num(rule40, 1)}",
                    "description": "Combined growth + profitability clears the SaaS quality bar, supporting durable compounding.",
                    "icon": "rocket_launch",
                    "tone": "accent"
                })

            if isinstance(roic, (int, float)) and roic > 10:
                drivers.append({
                    "title": "Strong Returns on Capital",
                    "metric": f"ROIC: {fmt_pct(roic, 1)}",
                    "description": "Efficient capital deployment suggests a defensible business model and reinvestment optionality.",
                    "icon": "trending_up",
                    "tone": "primary"
                })

            if isinstance(rev, (int, float)) and rev > 15:
                drivers.append({
                    "title": "Revenue Growth Momentum",
                    "metric": f"Revenue YoY: {fmt_pct(rev, 1)}",
                    "description": "Sustained growth expands the terminal value base; watch durability vs. one-off wins.",
                    "icon": "show_chart",
                    "tone": "primary"
                })

            if len(drivers) < 2 and isinstance(gm, (int, float)) and gm >= 70:
                drivers.append({
                    "title": "Gross Margin Strength",
                    "metric": f"Gross Margin: {fmt_pct(gm, 1)}",
                    "description": "High margins imply software-like economics and potential pricing power at scale.",
                    "icon": "savings",
                    "tone": "accent"
                })

            if len(drivers) < 2 and isinstance(ebitda_m, (int, float)) and ebitda_m > 0:
                drivers.append({
                    "title": "Operating Leverage",
                    "metric": f"EBITDA Margin: {fmt_pct(ebitda_m, 1)}",
                    "description": "Margin profile indicates scaling efficiency; upside if revenue growth stays strong.",
                    "icon": "stacked_line_chart",
                    "tone": "primary"
                })

            if not drivers:
                drivers.append({
                    "title": "Analysis Insights",
                    "metric": "",
                    "description": "Review the memo for the highest-conviction growth levers and catalysts.",
                    "icon": "analytics",
                    "tone": "primary"
                })
        except Exception:
            drivers = [{
                "title": "Analysis Insights",
                "metric": "",
                "description": "Review the memo for the highest-conviction growth levers and catalysts.",
                "icon": "analytics",
                "tone": "primary"
            }]

        output["growth_drivers"] = drivers[:3]
        
        # Activate kill switch on extreme distress (allows synthesizer to still run with warning)
        if extreme_distress:
            output["forensic_flags"] = result.Forensic_Flags + [
                f"EXTREME DISTRESS: Altman Z-Score {z_score} indicates high insolvency risk"
            ]
        
        return output
    except Exception as e:
        return {
            "health_score": 50, 
            "forensic_flags": [f"Parsing Error: {str(e)}"], 
            "valuation_range": {},
            "computed_metrics": computed_metrics
        }

def detective_node(state: AgentState):
    content = f"""
    TICKER: {state['ticker']}
    ARCHETYPE: {state.get('archetype')}
    
    GOAL: Collect the inputs needed for a QUALITATIVE THESIS DASHBOARD:
    - Gross margin (latest / trailing)
    - Founder voting power (% of votes)
    - US Commercial YoY Growth (latest / trailing)
    - Maven contract ceiling / value (Project Maven / DoD AI)

    Use Google Search Grounding (up to Dec 2025) and be specific.
    """
    
    # Use native grounding with HIGH thinking for qualitative analysis
    response_text = query_grounded_model(SYSTEM_PROMPT_DETECTIVE, content, thinking_level="HIGH")

    # --- Extract thesis inputs from the grounded research ---
    extracted = ThesisInputs()
    try:
        llm = get_llm().with_structured_output(ThesisInputs)
        prompt = f"""
Extract ONLY these fields from the report if present. If unknown, return null:
- founder_voting_power_pct (number)
- us_commercial_yoy_growth (string like '>50%')
- maven_contract_ceiling (string like '$1.3B')

REPORT:
{response_text}
"""
        extracted = llm.invoke(prompt)
    except Exception:
        extracted = ThesisInputs()

    # --- Get gross margin from financial data when available ---
    gm_pct = None
    try:
        # preferred: computed_metrics injected by accountant
        cm = state.get("computed_metrics") or {}
        gm_pct = cm.get("gross_margin_pct")
        if gm_pct is None:
            # fallback: yfinance info gross_margins is a fraction
            info = (((state.get("financial_data") or {}).get("structured") or {}).get("info") or {})
            gmf = info.get("gross_margins")
            if isinstance(gmf, (int, float)):
                gm_pct = float(gmf) * 100.0
    except Exception:
        gm_pct = None

    # --- PLTR-specific safe fallback (user-provided milestones) ---
    ticker = str(state.get("ticker") or "").upper()
    if ticker == "PLTR":
        if gm_pct is None:
            gm_pct = 82.47
        if extracted.founder_voting_power_pct is None:
            extracted.founder_voting_power_pct = 49.9
        if not extracted.us_commercial_yoy_growth:
            extracted.us_commercial_yoy_growth = ">50%"
        if not extracted.maven_contract_ceiling:
            extracted.maven_contract_ceiling = "$1.3B"

    # --- Build dashboard rows using the user's mapping logic (high-density UI-ready) ---
    gm_str = f"{gm_pct:.2f}%" if isinstance(gm_pct, (int, float)) else "N/A"
    founder_votes_str = f"{extracted.founder_voting_power_pct:.1f}%" if isinstance(extracted.founder_voting_power_pct, (int, float)) else "N/A"
    us_com_str = extracted.us_commercial_yoy_growth or "N/A"
    maven_str = extracted.maven_contract_ceiling or "N/A"

    moat_warning = None
    if isinstance(gm_pct, (int, float)) and gm_pct < 70:
        moat_warning = f"Moat Erosion: Gross margin {gm_pct:.1f}% (< 70%)"

    qualitative_dimensions = [
        {
            "dimension": "Durability",
            "thesis_label": "Ontology Lock-in",
            "metric_integration": f"Ontology Lock-in — {gm_str} Gross Margin",
            "explanation": "≥80% gross margin is consistent with high switching costs at the data/ontology layer, making removal operationally prohibitive.",
            "warning": moat_warning
        },
        {
            "dimension": "Execution",
            "thesis_label": "Founder Governance",
            "metric_integration": f"Founder Governance — {founder_votes_str} Founder Voting Power",
            "explanation": "Near-majority control signals strategic autonomy, enabling long-horizon R&D cycles without quarterly institutional reprisal.",
            "warning": None
        },
        {
            "dimension": "Relevance",
            "thesis_label": "Commercial Adoption",
            "metric_integration": f"Commercial Adoption — {us_com_str} US Commercial YoY Growth",
            "explanation": "Sustained >50% commercial growth validates the pivot to scalable SaaS product-market fit beyond government/consulting.",
            "warning": None
        },
        {
            "dimension": "Context",
            "thesis_label": "Western Defense Primacy",
            "metric_integration": f"Western Defense Primacy — {maven_str} Maven Contract Ceiling",
            "explanation": "A Maven-scale ceiling is a 'geopolitical utility' seal of approval, implying a national-security valuation floor.",
            "warning": None
        }
    ]

    qualitative_unfair_advantage = (
        "Unfair Advantage: Founder-governed roadmap + embedded defense utility creates durable strategic autonomy and procurement leverage, compounding terminal value."
    )

    return {
        "qualitative_report": response_text,
        "qualitative_dimensions": qualitative_dimensions,
        "qualitative_unfair_advantage": qualitative_unfair_advantage
    }

def skeptic_node(state: AgentState):
    content = f"""
    TICKER: {state['ticker']}
    FORENSIC FLAGS: {state.get('forensic_flags')}
    
    GOAL: Find the BEAR CASE and THESIS KILL SHOT using Google Search Grounding (up to Dec 2025).
    """
    
    # 1. Research with native grounding
    response_text = query_grounded_model(SYSTEM_PROMPT_SKEPTIC, content, thinking_level="HIGH")
    
    # 2. Structure the output
    llm = get_llm().with_structured_output(SkepticOutput)
    structuring_prompt = f"""
    Turn this research report into a structured list of Thesis Kill Shots.
    
    REPORT:
    {response_text}
    """
    try:
        result = llm.invoke(structuring_prompt)
        # Convert Pydantic models to dicts for state serialization
        kill_shots_dicts = [shot.model_dump() for shot in result.kill_shots]
        
        # --- UI alerts for Skeptic's Corner ---
        alerts = []
        try:
            flags = state.get("forensic_flags") or []
            for flag in flags[:2]:
                title = (str(flag).split(":")[0] or "Risk Flag").strip()
                alerts.append({
                    "title": title[:60],
                    "metric": "",
                    "description": str(flag)[:220],
                    "icon": "error",
                    "tone": "secondary"
                })
            for shot in kill_shots_dicts[:2]:
                title = (shot.get("trigger_event") or "Kill Shot").strip()
                meta = f"Prob: {shot.get('probability')} · Impact: {shot.get('impact')}"
                alerts.append({
                    "title": title[:60],
                    "metric": meta,
                    "description": (shot.get("description") or "")[:220],
                    "icon": "warning",
                    "tone": "secondary"
                })
            alerts = alerts[:3]
        except Exception:
            alerts = []

        if not alerts:
            alerts = [{
                "title": "No Major Red Flags",
                "metric": "",
                "description": "No critical risks surfaced in this pass; maintain disciplined sizing and monitor thesis drift.",
                "icon": "verified_user",
                "tone": "neutral"
            }]

        return {"bear_thesis": kill_shots_dicts, "skeptic_alerts": alerts}
    except Exception:
        # Fallback if structuring fails
        fallback_shots = [{"trigger_event": "Parsing Error", "probability": "Unknown", "impact": "Unknown", "description": response_text[:500]}]
        return {
            "bear_thesis": fallback_shots,
            "skeptic_alerts": [{
                "title": "Risk Synthesis Unavailable",
                "metric": "",
                "description": response_text[:220],
                "icon": "warning",
                "tone": "secondary"
            }]
        }

def synthesizer_node(state: AgentState):
    llm = get_llm()
    
    content = f"""
    TICKER: {state['ticker']}
    ARCHETYPE: {state.get('archetype')}
    
    ACCOUNTANT REPORT:
    Score: {state.get('health_score')}
    Flags: {state.get('forensic_flags')}
    Valuations: {state.get('valuation_range')}
    
    DETECTIVE REPORT:
    {state.get('qualitative_report')}
    
    SKEPTIC REPORT:
    {json.dumps(state.get('bear_thesis'), indent=2)}
    """
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT_SYNTHESIZER),
        HumanMessage(content=content)
    ]
    
    response = llm.invoke(messages)
    
    # Handle gemini-3-flash complex content structure
    content = response.content
    if isinstance(content, list):
        # Extract text from parts
        content = "".join([part.get("text", "") for part in content if "text" in part])
    elif isinstance(content, str) and content.startswith("[{'type':"):
        # Handle stringified list if applicable
        try:
            parsed = json.loads(content.replace("'", '"')) # Basic attempt, or just use ast.literal_eval
            content = "".join([part.get("text", "") for part in parsed if "text" in part])
        except:
            pass # Keep as is if parsing fails
            
    return {"final_verdict": content}


# --- Agent Follow-Up Discussion ---

AGENT_FOLLOW_UP_PROMPTS = {
    "accountant": """You are the ACCOUNTANT agent from a stock analysis framework.
You previously analyzed {ticker} and provided financial health metrics.

ORIGINAL ANALYSIS CONTEXT:
{context}

COMPUTED METRICS (verified, programmatic):
{metrics}

The user has a follow-up question. Answer concisely using the data above.
Stay in character as a forensic accountant. Be precise with numbers.""",

    "detective": """You are the DETECTIVE agent from a stock analysis framework.
You previously analyzed {ticker}'s moat, management, and qualitative factors.

ORIGINAL ANALYSIS CONTEXT:
{context}

The user has a follow-up question. Answer concisely using your prior research.
Stay in character as an investigative analyst. Reference specific sources when possible.""",

    "skeptic": """You are the SKEPTIC agent from a stock analysis framework.
You previously analyzed the bear case for {ticker}.

ORIGINAL ANALYSIS CONTEXT:
{context}

The user has a follow-up question. Answer concisely but maintain your skeptical stance.
Stay in character as a contrarian analyst. Highlight risks and kill shots."""
}

def agent_follow_up(agent_type: str, ticker: str, original_context: str, 
                    computed_metrics: dict, user_question: str) -> str:
    """
    Query an agent for follow-up discussion using cached context.
    
    Args:
        agent_type: "accountant", "detective", or "skeptic"
        ticker: Stock ticker symbol
        original_context: The original report section from this agent
        computed_metrics: The computed metrics dict (for accountant)
        user_question: The user's follow-up question
    
    Returns:
        Agent response as markdown string
    """
    from datetime import datetime
    
    if agent_type not in AGENT_FOLLOW_UP_PROMPTS:
        return f"Error: Unknown agent type '{agent_type}'"
    
    # Build system prompt with context
    system_prompt = AGENT_FOLLOW_UP_PROMPTS[agent_type].format(
        ticker=ticker,
        context=original_context[:3000] if original_context else "No prior context available.",
        metrics=json.dumps(computed_metrics, indent=2, default=str)[:1500] if computed_metrics else "N/A"
    )
    
    user_prompt = f"FOLLOW-UP QUESTION: {user_question}\n\nProvide a concise, focused response."
    
    # Use cache for repeated questions
    current_date = datetime.now().strftime("%Y-%m-%d")
    raw_key = f"followup::{current_date}::{agent_type}::{ticker}::{user_question[:100]}"
    hashed_key = hashlib.sha256(raw_key.encode()).hexdigest()
    
    # Check cache first
    cached = _get_from_cache(hashed_key)
    if cached:
        print(f" [CACHE HIT] Serving cached follow-up response for {agent_type}")
        return cached
    
    # Use LangChain LLM (no grounding needed for follow-up - uses cached context)
    try:
        llm = get_llm(thinking=False)
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        response = llm.invoke(messages)
        
        # Extract text
        result = response.content
        if isinstance(result, list):
            result = "".join([part.get("text", "") for part in result if "text" in part])
        
        # Cache the response
        _save_to_cache(hashed_key, result)
        
        return result
        
    except Exception as e:
        return f"Error during follow-up: {str(e)}"

