import streamlit as st
import os
import json
import time
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
from fuw_agent.graph import create_graph
from fuw_agent.nodes import agent_follow_up
import pandas as pd

# Page Config
st.set_page_config(page_title="FUW Multi-Agent Analyst", page_icon="📈", layout="wide")

# --- 🎨 2026 UI Upgrade: Cyberpunk/Glassmorphism CSS ---
st.markdown("""
<style>
    /* Global App Styling */
    .stApp {
        background-color: #0e1117;
    }
    
    /* Custom Button Styling - Glowing Effect */
    div.stButton > button:first-child {
        background: linear-gradient(45deg, #FF4B4B, #FF914D);
        border: none;
        color: white;
        box-shadow: 0 4px 14px 0 rgba(255, 75, 75, 0.39);
        transition: transform 0.2s, box-shadow 0.2s;
        border-radius: 8px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    div.stButton > button:first-child:hover {
        transform: scale(1.02);
        box-shadow: 0 6px 20px 0 rgba(255, 75, 75, 0.60);
    }
    
    /* Sidebar Polish */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Card/Container Styling */
    .report-view {
        background-color: #161b22;
        padding: 2rem;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.05);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    /* Status Container Styling */
    .stStatusWidget {
        background-color: #161b22;
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Load Environment
load_dotenv()
if "GOOGLE_API_KEY" not in os.environ:
    st.error("GOOGLE_API_KEY not found in environment. Please check .env file.")
    st.stop()

# --- History Database Functions ---
HISTORY_DB = ".run_history.db"

def init_history_db():
    """Initialize the history database."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS run_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT,
                run_date TEXT,
                run_time TEXT,
                mode TEXT,
                duration TEXT,
                health_score INTEGER,
                verdict TEXT,
                final_report TEXT,
                metadata TEXT
            )
        """)
        conn.commit()

def save_run_to_history(ticker, metadata, final_report, health_score=None, verdict=None):
    """Save a completed run to history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute("""
            INSERT INTO run_history (ticker, run_date, run_time, mode, duration, health_score, verdict, final_report, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticker,
            datetime.now().strftime("%Y-%m-%d"),
            datetime.now().strftime("%H:%M:%S"),
            metadata.get("mode", "Unknown"),
            metadata.get("duration", "N/A"),
            health_score,
            verdict,
            final_report or "",
            json.dumps(metadata)
        ))
        conn.commit()

def get_run_history(limit=50):
    """Get recent run history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        cursor = conn.execute("""
            SELECT id, ticker, run_date, run_time, mode, duration, health_score, verdict
            FROM run_history 
            ORDER BY id DESC 
            LIMIT ?
        """, (limit,))
        return cursor.fetchall()

def get_run_details(run_id):
    """Get full details of a specific run."""
    with sqlite3.connect(HISTORY_DB) as conn:
        cursor = conn.execute("""
            SELECT ticker, run_date, run_time, mode, duration, health_score, verdict, final_report, metadata
            FROM run_history 
            WHERE id = ?
        """, (run_id,))
        return cursor.fetchone()

def delete_run(run_id):
    """Delete a run from history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute("DELETE FROM run_history WHERE id = ?", (run_id,))
        conn.commit()

def clear_all_history():
    """Clear all run history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute("DELETE FROM run_history")
        conn.commit()

# Initialize history database
init_history_db()

# Title and Input
st.title("📈 FUW Multi-Agent Framework v2")
st.markdown("Powered by **Gemini 3.0 Flash** & **Google Grounding**")

# Session State
if "logs" not in st.session_state:
    st.session_state.logs = []
if "run_metadata" not in st.session_state:
    st.session_state.run_metadata = {}
if "view_history_id" not in st.session_state:
    st.session_state.view_history_id = None
# Chat state for agent follow-up
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # List of {agent, role, content}
if "last_report" not in st.session_state:
    st.session_state.last_report = None
if "last_ticker" not in st.session_state:
    st.session_state.last_ticker = None
if "last_metrics" not in st.session_state:
    st.session_state.last_metrics = None

# --- Sidebar ---
with st.sidebar:
    st.header("Configuration")
    
    # Tab-like navigation
    nav_option = st.radio("Navigation", ["🔍 New Analysis", "📚 History"], horizontal=True)
    
    if nav_option == "🔍 New Analysis":
        ticker = st.text_input("Ticker Symbol", value="PLTR", help="Enter a stock ticker (e.g., AAPL, TSLA)").upper()
        
        st.divider()
        st.markdown("### Analysis Mode")
        analysis_mode = st.radio(
            "Select Mode",
            ["🚀 Fast Mode", "🔬 Deep Mode"],
            index=1,
            help="Fast Mode: Lower thinking level, faster results. Deep Mode: High thinking, thorough analysis."
        )
        
        run_btn = st.button("Run Analysis", type="primary")
        
        st.divider()
        st.markdown("### Agents Active")
        st.markdown("- 🧠 **Orchestrator**")
        st.markdown("- 🕵️ **Gatherer** (Grounding)")
        st.markdown("- 🔢 **Accountant**")
        st.markdown("- 🔍 **Detective** (Grounding)")
        st.markdown("- 🐻 **Skeptic** (Grounding)")
        st.markdown("- 📝 **Synthesizer**")
    else:
        # History view
        st.markdown("### 📚 Run History")
        history = get_run_history(50)
        
        if history:
            # Group by date
            dates = {}
            for run in history:
                run_id, ticker_h, run_date, run_time, mode, duration, health, verdict = run
                if run_date not in dates:
                    dates[run_date] = []
                dates[run_date].append(run)
            
            for date in sorted(dates.keys(), reverse=True):
                with st.expander(f"📅 {date} ({len(dates[date])} runs)", expanded=(date == list(sorted(dates.keys(), reverse=True))[0])):
                    for run in dates[date]:
                        run_id, ticker_h, run_date, run_time, mode, duration, health, verdict = run
                        health_emoji = "🟢" if health and health > 50 else "🟡" if health and health > 30 else "🔴" if health else "⚪"
                        
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            if st.button(f"{health_emoji} {ticker_h} @ {run_time} ({duration})", key=f"view_{run_id}"):
                                st.session_state.view_history_id = run_id
                        with col2:
                            if st.button("🗑️", key=f"del_{run_id}", help="Delete this run"):
                                delete_run(run_id)
                                st.rerun()
            
            st.divider()
            if st.button("🗑️ Clear All History", type="secondary"):
                clear_all_history()
                st.rerun()
        else:
            st.info("No history yet. Run an analysis to start building history.")
        
        run_btn = False  # Don't run in history mode
        ticker = None

def run_agent_framework(ticker_input, fast_mode=False):
    graph = create_graph()
    initial_state = {"ticker": ticker_input}
    
    # Initialize run metadata
    run_start = time.time()
    st.session_state.logs = []
    st.session_state.run_metadata = {
        "ticker": ticker_input,
        "mode": "Fast" if fast_mode else "Deep",
        "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "agents_completed": [],
        "cache_hits": 0,
        "errors": []
    }
    
    health_score = None
    
    health_score = None
    
    # Toast notification
    st.toast(f"🚀 Initializing agents for {ticker_input}...", icon="🤖")
    
    # Progress Container - Native Streamlit Status
    with st.status("🚀 Orchestrating AI Agents...", expanded=True) as status:
    
        # Run the graph stream
        try:
            for event in graph.stream(initial_state):
                for agent_name, agent_output in event.items():
                    
                    # Track agent completion
                    st.session_state.run_metadata["agents_completed"].append(agent_name)
                    
                    # Capture health score for history
                    if agent_name == "accountant" and isinstance(agent_output, dict):
                        health_score = agent_output.get("health_score")
                    
                    # Check for actual errors in output
                    if isinstance(agent_output, dict):
                        raw_text = agent_output.get("financial_data", {}).get("raw_text", "") if isinstance(agent_output.get("financial_data"), dict) else ""
                        if "[GROUNDING ERROR]" in str(raw_text):
                            st.session_state.run_metadata["errors"].append(f"{agent_name}: grounding error")
                        structured = agent_output.get("financial_data", {}).get("structured", {}) if isinstance(agent_output.get("financial_data"), dict) else {}
                        errors_list = structured.get("errors", []) if isinstance(structured, dict) else []
                        if errors_list and len(errors_list) > 0:
                            st.session_state.run_metadata["errors"].append(f"{agent_name}: {len(errors_list)} data issues")
                    
                    # Update Status
                    st.write(f"✅ **{agent_name.title()}** completed task.")
                    
                    # Log the step
                    st.session_state.logs.append({
                        "agent": agent_name,
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                        "output_size": len(str(agent_output))
                    })
                
                # Expandable Log for this step
                with st.expander(f"{agent_name.upper()} Output", expanded=False):
                    if isinstance(agent_output, dict):
                        if "computed_metrics" in agent_output:
                            st.markdown("**📊 Computed Metrics:**")
                            metrics = agent_output["computed_metrics"]
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Rule of 40", f"{metrics.get('rule_of_40', 'N/A'):.1f}" if metrics.get('rule_of_40') else "N/A")
                            with col2:
                                st.metric("ROIC", f"{metrics.get('roic', 'N/A')}%" if metrics.get('roic') else "N/A")
                            with col3:
                                z_data = metrics.get('altman_z', {})
                                z_score = z_data.get('z_score', 'N/A') if isinstance(z_data, dict) else 'N/A'
                                st.metric("Altman Z", z_score)
                        
                        if "forensic_flags" in agent_output and agent_output["forensic_flags"]:
                            flags = agent_output["forensic_flags"]
                            if any("EXTREME" in str(f).upper() or "DISTRESS" in str(f).upper() for f in flags):
                                st.error(f"⚠️ **Forensic Flags:** {', '.join(flags)}")
                            else:
                                st.warning(f"🚩 **Forensic Flags:** {', '.join(flags)}")
                        
                        st.json(agent_output)
                    else:
                        st.write(agent_output)

                # Store important artifacts for final display
                if agent_name == "synthesizer":
                    st.session_state.run_metadata["duration"] = f"{time.time() - run_start:.1f}s"
                    final_report = agent_output.get("final_verdict")
                    
                    # Save to history
                    verdict = "BUY" if "BUY" in str(final_report).upper()[:200] else "WATCH" if "WATCH" in str(final_report).upper()[:200] else "AVOID" if "AVOID" in str(final_report).upper()[:200] else None
                    save_run_to_history(ticker_input, st.session_state.run_metadata, final_report, health_score, verdict)
                    
                    return final_report
            
            # Update status on completion
            status.update(label="Analysis Complete! ✅", state="complete", expanded=False)
                    
        except Exception as e:
            st.session_state.run_metadata["errors"].append(str(e))
            st.error(f"❌ Error during execution: {str(e)}")
            st.session_state.run_metadata["duration"] = f"{time.time() - run_start:.1f}s"
            save_run_to_history(ticker_input, st.session_state.run_metadata, None, health_score, "ERROR")
            return None
    
    st.session_state.run_metadata["duration"] = f"{time.time() - run_start:.1f}s"
    save_run_to_history(ticker_input, st.session_state.run_metadata, None, health_score, None)
    return None

# --- Main Content Area ---

# View history run if selected
if st.session_state.view_history_id:
    run_data = get_run_details(st.session_state.view_history_id)
    if run_data:
        ticker_h, run_date, run_time, mode, duration, health, verdict, final_report, metadata = run_data
        
        st.markdown(f"### 📜 Historical Run: {ticker_h}")
        st.caption(f"Run on {run_date} at {run_time}")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Ticker", ticker_h)
        with col2:
            st.metric("Mode", mode)
        with col3:
            st.metric("Duration", duration)
        with col4:
            health_color = "🟢" if health and health > 50 else "🟡" if health and health > 30 else "🔴" if health else "N/A"
            st.metric("Health", f"{health_color} {health}" if health else "N/A")
        
        if verdict:
            verdict_colors = {"BUY": "green", "WATCH": "orange", "AVOID": "red", "ERROR": "red"}
            st.markdown(f"**Verdict:** :{verdict_colors.get(verdict, 'gray')}[{verdict}]")
        
        st.divider()
        if final_report:
            st.markdown(final_report)
        else:
            st.warning("No final report was generated for this run.")
        
        if st.button("← Back to New Analysis"):
            st.session_state.view_history_id = None
            st.rerun()

# Run new analysis
elif run_btn and ticker:
    st.divider()
    
    fast_mode = "Fast" in analysis_mode
    
    with st.spinner(f"Agents analyzing {ticker}... This may take 30-60 seconds."):
        final_report = run_agent_framework(ticker, fast_mode=fast_mode)
    
    # Show Run Metadata - Bento Grid Style
    meta = st.session_state.run_metadata
    
    st.markdown("### 📊 Executive Dashboard")
    
    # Top-level metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Ticker", meta.get("ticker", "N/A"), help="Stock Ticker Symbol")
    with col2:
        st.metric("Mode", meta.get("mode", "N/A"), help="Analysis Depth")
    with col3:
        st.metric("Duration", meta.get("duration", "N/A"), help="Total Execution Time")
    with col4:
        # Determine Health Delta/Color if possible (mock logic for demo)
        health_display = "N/A"
        if st.session_state.last_metrics:
           health_display = f"{st.session_state.last_metrics.get('health_score', 'N/A')}/100"
        st.metric("Health Score", health_display, delta="AI Computed", delta_color="normal")

    # Financial Metrics Grid
    if st.session_state.last_metrics:
        st.markdown("") # Spacer
        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
        metrics = st.session_state.last_metrics
        with m_col1:
             st.metric("Rule of 40", f"{metrics.get('rule_of_40', 0):.1f}" if metrics.get('rule_of_40') else "N/A")
        with m_col2:
            st.metric("ROIC", f"{metrics.get('roic', 0)}%" if metrics.get('roic') else "N/A")
        with m_col3:
            z_data = metrics.get('altman_z', {})
            z_score = z_data.get('z_score', 'N/A') if isinstance(z_data, dict) else 'N/A'
            st.metric("Altman Z-Score", z_score)
        with m_col4:
            st.metric("Agents Active", len(meta.get("agents_completed", [])))

    
    if meta.get("errors"):
        st.error(f"⚠️ Errors encountered: {', '.join(meta['errors'])}")
    
    if final_report:
        st.success("Analysis Complete! ✅ Saved to history.")
        st.markdown("---")
        st.subheader("📜 Final Investment Memo")
        st.markdown(final_report)
        
        # Store for chat follow-up
        st.session_state.last_report = final_report
        st.session_state.last_ticker = ticker
        
        # NOTE: computed_metrics are already stored in loop, but ensuring they are set here for safety if not loop
        if "computed_metrics" in st.session_state.run_metadata:
             st.session_state.last_metrics = st.session_state.run_metadata.get("computed_metrics")
        
        # Reset chat if this is a new run (which it is)
        st.session_state.chat_history = [] 
        
        # --- Multi-Agent Chat Interface (Generative UI) ---
        st.divider()
        st.subheader("💬 Consensus Chamber")
        st.caption("Challenge the agents or ask for clarification. The entire council is listening.")

        # Display Chat History
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                if message["role"] != "user":
                     st.write(f"**{message.get('agent', 'System').title()}**: {message['content']}")
                else:
                    st.write(message["content"])

        # Chat Input
        if prompt := st.chat_input(f"Ask about {ticker}..."):
            # Add user message
            st.session_state.chat_history.append({"role": "user", "content": prompt, "agent": "User"})
            with st.chat_message("user"):
                st.write(prompt)

            # Route to an agent (Simple heuristic or default to Synthesizer/Orchestrator, 
            # but user originally selected. Let's auto-select or infer. 
            # For simplicity in this UI pattern, we might default to Synthesizer or pick one. 
            # Or we can keep the selector ABOVE the chat input? 
            # Let's keep a small selector or just default to Synthesizer for now to keep it clean, 
            # or maybe "General" which implies the graph. 
            # BUT the backend `agent_follow_up` needs a specific agent.
            # I will add a small column selection for the target agent ABOVE the chat area or near it.
            # actually better: infer from context? No, too complex. 
            # Let's just add a small radio/select before the chat input.)
            
            # We need the agent choice. st.chat_input doesn't allow extra widgets easily *inside* it.
            # So I'll default to "Accountant" or "Skeptic" if keywords present, else "Synthesizer" (if supported).
            # Existing `agent_follow_up` takes agent_type.
            # Let's use a default for now or a small selectbox at the top of the chat section.
            pass # Placeholder for logic below

        # Agent Routing Logic (Outside the if prompt to be available)
        # We put the selector above the messages? No, maybe in a sidebar or just above.
        target_agent = st.selectbox("Direct question to:", ["synthesizer", "accountant", "detective", "skeptic"], 0, format_func=lambda x: x.title(), key="chat_target_agent")

        if prompt: # Proceed if prompt was actually entered
             with st.chat_message("assistant"):
                with st.spinner(f"{target_agent.title()} is thinking..."):
                    response = agent_follow_up(
                        agent_type=target_agent,
                        ticker=ticker,
                        original_context=final_report,
                        computed_metrics=st.session_state.last_metrics,
                        user_question=prompt
                    )
                    st.write(f"**{target_agent.title()}**: {response}")
            
             st.session_state.chat_history.append({"role": "assistant", "content": response, "agent": target_agent})
    else:
        st.warning("Analysis finished without a final report (or stopped early).")
    
    # Show detailed logs in sidebar
    with st.sidebar:
        st.divider()
        st.markdown("### 📋 Run Log")
        for log in st.session_state.logs:
            st.caption(f"[{log['timestamp']}] {log['agent'].title()} ({log['output_size']} chars)")

# Custom CSS for polish
st.markdown("""
<style>
    .stButton>button {
        width: 100%;
    }
    .report-view {
        background-color: #0e1117;
        padding: 2rem;
        border-radius: 10px;
        border: 1px solid #30333d;
    }
</style>
""", unsafe_allow_html=True)
