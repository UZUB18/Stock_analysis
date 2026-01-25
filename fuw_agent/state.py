from typing import TypedDict, List, Optional, Dict, Any

class AgentState(TypedDict):
    """
    The state definition for the FUW Multi-Agent Framework.
    """
    ticker: str
    archetype: Optional[str]
    # Orchestrator directives
    strategy_directive: Optional[str]  # Instructions for downstream agents
    
    # Financial data gathered by Agent A
    financial_data: Optional[Dict[str, Any]]
    data_quality_ok: Optional[bool]  # True if data gathering succeeded with minimal errors
    
    # Flags raised by Agent B
    forensic_flags: Optional[List[str]]
    health_score: Optional[int]
    valuation_range: Optional[Dict[str, str]]
    computed_metrics: Optional[Dict[str, Any]]  # Python-computed metrics for accuracy
    growth_drivers: Optional[List[Dict[str, Any]]]
    
    # Qualitative report from Agent C
    qualitative_report: Optional[str]
    qualitative_dimensions: Optional[List[Dict[str, str]]]
    qualitative_unfair_advantage: Optional[str]
    # Bear thesis from Agent E
    bear_thesis: Optional[Any]
    skeptic_alerts: Optional[List[Dict[str, Any]]]
    # Final verdict from Agent D
    final_verdict: Optional[str]
    
    # Internal flow control
    kill_switch_active: bool
    reason_for_stop: Optional[str]
    next_agent: Optional[str]

