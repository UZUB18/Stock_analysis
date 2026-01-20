from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import (
    orchestrator_node,
    gatherer_node,
    accountant_node,
    detective_node,
    skeptic_node,
    synthesizer_node
)

def create_graph():
    workflow = StateGraph(AgentState)

    # Add Nodes
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("gatherer", gatherer_node)
    workflow.add_node("accountant", accountant_node)
    workflow.add_node("detective", detective_node)
    workflow.add_node("skeptic", skeptic_node)
    workflow.add_node("synthesizer", synthesizer_node)

    # Set Entry Point
    workflow.set_entry_point("orchestrator")

    # --- Enhanced Conditional Logic ---
    
    def orchestrator_condition(state):
        """Stop early if orchestrator triggers kill switch."""
        if state.get("kill_switch_active"):
            return "STOP"
        return "gatherer"
    
    def gatherer_condition(state):
        """Stop early if data quality is too poor to continue."""
        if not state.get("data_quality_ok", True):
            # Poor data quality - still try accountant but flag it
            print(" [ROUTING] Warning: Data quality issues detected, proceeding with caution")
        return "accountant"
    
    def accountant_condition(state):
        """
        Enhanced routing based on health score and computed metrics.
        - Health Score < 20: Extreme distress, skip to synthesizer with warning
        - Health Score < 30: Distress detected, end analysis
        - Otherwise: Proceed to detective + skeptic parallel analysis
        """
        health_score = state.get("health_score", 100)
        
        # Extreme distress - skip detailed analysis, go straight to synthesizer
        if health_score < 20:
            print(f" [ROUTING] Health Score {health_score} - Extreme distress, fast-tracking to synthesizer")
            return "synthesizer"
        
        # Moderate distress - original behavior: end analysis
        if health_score < 30:
            print(f" [ROUTING] Health Score {health_score} - Distress detected, ending analysis")
            return END
        
        # Normal flow: parallel detective + skeptic
        return ["detective", "skeptic"]

    # --- Edges ---
    
    workflow.add_conditional_edges(
        "orchestrator",
        orchestrator_condition,
        {
            "STOP": END,
            "gatherer": "gatherer"
        }
    )

    # Gatherer now has a condition (always goes to accountant, but logs warnings)
    workflow.add_conditional_edges(
        "gatherer",
        gatherer_condition,
        {
            "accountant": "accountant"
        }
    )

    # Accountant has enhanced routing
    workflow.add_conditional_edges(
        "accountant",
        accountant_condition,
        {
            "detective": "detective",
            "skeptic": "skeptic",
            "synthesizer": "synthesizer",
            END: END
        }
    )

    # Parallel branches come back to synthesizer
    workflow.add_edge("detective", "synthesizer")
    workflow.add_edge("skeptic", "synthesizer")
    
    workflow.add_edge("synthesizer", END)

    return workflow.compile()

