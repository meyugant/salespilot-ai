from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.ai.analysis import AnalysisError, analyze_lead
from app.ai.tools import search_suppliers
from app.models.lead import Lead
from app.schemas.analysis import LeadAnalysisLLMOutput


class LeadWorkflowState(TypedDict):
    
    #The shared state object every node reads from and writes to.
    lead: Lead
    analysis: LeadAnalysisLLMOutput | None
    needs_suppliers: bool
    suppliers: list[dict]
    summary: str
    error: str | None


# --- Nodes ------
# Each node is a plain function: takes the current state, returns a
# dict of the fields it wants to update. LangGraph merges that dict
# into the shared state before running the next node.


def analyze_lead_node(state: LeadWorkflowState) -> dict:
    try:
        analysis = analyze_lead(state["lead"])
        return {"analysis": analysis}
    except AnalysisError as exc:
        return {"error": str(exc)}


def decide_if_supplier_search_needed(state: LeadWorkflowState) -> str:
    """
    The one branch in this graph. Returns the NAME of the next node to
    run - LangGraph calls this a "conditional edge". Simple rule: only
    bother searching for suppliers if the lead scored well enough to be
    worth acting on (score >= 5, i.e. MEDIUM or HIGH priority) and the
    analysis step didn't fail.
    """
    if state.get("error"):
        return "skip_supplier_search"
    if state["analysis"] and state["analysis"].lead_score >= 5:
        return "search_suppliers"
    return "skip_supplier_search"


def search_suppliers_node(state: LeadWorkflowState, db: Session) -> dict:
    """
    (only runs if the branch above chose it): find matching
    suppliers using the same search_suppliers tool from Phase 7.

    """
    lead = state["lead"]
    result = search_suppliers(db, location=lead.location, max_results=3)
    return {"suppliers": result["suppliers"], "needs_suppliers": True}


def skip_supplier_search_node(state: LeadWorkflowState) -> dict:
    """The other branch: lead wasn't strong enough to bother sourcing
    suppliers yet, so we skip straight to summarizing why."""
    return {"suppliers": [], "needs_suppliers": False}


def generate_summary_node(state: LeadWorkflowState) -> dict:
    """
    Final step: put together one short plain-English summary combining
    the analysis and (if we searched) the supplier results. 
    """
    if state.get("error"):
        return {"summary": f"Analysis could not be completed: {state['error']}"}

    analysis = state["analysis"]
    parts = [
        f"Lead scored {analysis.lead_score}/10 ({analysis.intent}).",
        analysis.reasoning_summary,
    ]

    if state["needs_suppliers"] and state["suppliers"]:
        names = ", ".join(s["name"] for s in state["suppliers"])
        parts.append(f"Found {len(state['suppliers'])} matching supplier(s): {names}.")
    elif state["needs_suppliers"]:
        parts.append("No matching suppliers were found in the database.")
    else:
        parts.append("Supplier search was skipped because the lead score was too low to act on yet.")

    parts.append(f"Recommended action: {analysis.recommended_action}")
    return {"summary": " ".join(parts)}


def build_lead_workflow_graph(db: Session):
    """
    Builds and compiles the graph.
    """
    graph = StateGraph(LeadWorkflowState)

    graph.add_node("analyze_lead", analyze_lead_node)
    graph.add_node("search_suppliers", lambda state: search_suppliers_node(state, db))
    graph.add_node("skip_supplier_search", skip_supplier_search_node)
    graph.add_node("generate_summary", generate_summary_node)

    graph.set_entry_point("analyze_lead")

    graph.add_conditional_edges(
        "analyze_lead",
        decide_if_supplier_search_needed,
        {
            "search_suppliers": "search_suppliers",
            "skip_supplier_search": "skip_supplier_search",
        },
    )
    graph.add_edge("search_suppliers", "generate_summary")
    graph.add_edge("skip_supplier_search", "generate_summary")
    graph.add_edge("generate_summary", END)

    return graph.compile()


def run_lead_workflow(lead: Lead, db: Session) -> LeadWorkflowState:
    """
    Convenience entry point: builds the graph and runs it for one lead,
    returning the final state (which now has analysis, suppliers, and
    summary all filled in).
    """
    workflow = build_lead_workflow_graph(db)
    initial_state: LeadWorkflowState = {
        "lead": lead,
        "analysis": None,
        "needs_suppliers": False,
        "suppliers": [],
        "summary": "",
        "error": None,
    }
    return workflow.invoke(initial_state)
