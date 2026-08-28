"""
LangGraph workflow for lead analysis.

WHAT IS LANGGRAPH? A small library for building a multi-step AI
workflow as an explicit graph of steps ("nodes") connected by edges,
instead of one long function with a bunch of if/else logic buried
inside it. Each node is just a normal Python function. LangGraph's
job is only to run them in the right order and pass a shared "state"
dict from one node to the next.

WHY USE IT INSTEAD OF JUST CALLING FUNCTIONS IN ORDER? For a workflow
this small, plain function calls would honestly work too - and that's
worth saying plainly. The benefit LangGraph adds is making the steps
and the branching visible as data (nodes + edges) rather than hidden
inside nested if-statements, which matters more as a workflow grows
more steps or more branches. Here we keep it intentionally small (5
nodes, 1 branch) so the graph is easy to read end-to-end.

THE WORKFLOW (matches the project's architecture diagram):

    START
      |
      v
    analyze_lead_node        <- calls our existing analyze_lead() (Phase 6/8)
      |
      v
    decide_if_supplier_search_needed   <- one simple yes/no branch
      |                    |
      | (score >= 5)       | (score < 5, not worth sourcing suppliers yet)
      v                    v
    search_suppliers_node   skip_supplier_search_node
      |                    |
      +--------+-----------+
               v
    generate_summary_node    <- combines everything into one plain-English summary
               |
               v
              END

The "shared state" is just a dict that starts with a lead's data and
gets more fields added to it as each node runs - each node reads what
it needs from the state and returns the new fields to add.
"""

from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.ai.analysis import AnalysisError, analyze_lead
from app.ai.tools import search_suppliers
from app.models.lead import Lead
from app.schemas.analysis import LeadAnalysisLLMOutput


class LeadWorkflowState(TypedDict):
    """
    The shared state object every node reads from and writes to.

    Starts with just `lead` filled in. Each node below adds more keys
    as the workflow progresses (analysis, then needs_suppliers, then
    suppliers, then summary) - by the end, all the fields are filled.
    """

    lead: Lead
    analysis: LeadAnalysisLLMOutput | None
    needs_suppliers: bool
    suppliers: list[dict]
    summary: str
    error: str | None


# --- Nodes -----------------------------------------------------------------
# Each node is a plain function: takes the current state, returns a
# dict of the fields it wants to update. LangGraph merges that dict
# into the shared state before running the next node.


def analyze_lead_node(state: LeadWorkflowState) -> dict:
    """Step 1: run the existing structured analysis (Phase 6/8) on the lead."""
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
    Step 3 (only runs if the branch above chose it): find matching
    suppliers using the same search_suppliers tool from Phase 7.

    Note: we search by location only, not by lead.industry. That's
    because Lead.industry is a business sector (e.g. "Construction",
    "Retail" - what business the buyer is in) while Supplier.industry
    is a product category (e.g. "Office Furniture", "Printers" - what
    the supplier sells). Those two are different things and rarely
    match as text, so filtering suppliers by the lead's business
    sector would almost always return nothing. Matching suppliers to a
    lead's actual product category (parsed from free-text requirement
    text) is exactly the kind of smarter matching Phase 10 adds.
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
    the analysis and (if we searched) the supplier results. This is
    plain Python string-building, not another LLM call - we already
    have the reasoning_summary from the analysis step, no need to ask
    the model to summarize its own summary again.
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
    Builds and compiles the graph. Takes a db session because
    search_suppliers_node needs one - passed in via a small wrapper
    function (LangGraph nodes only receive the state, so anything else
    a node needs, like a db session, has to be captured in a closure).
    """
    graph = StateGraph(LeadWorkflowState)

    graph.add_node("analyze_lead", analyze_lead_node)
    graph.add_node("search_suppliers", lambda state: search_suppliers_node(state, db))
    graph.add_node("skip_supplier_search", skip_supplier_search_node)
    graph.add_node("generate_summary", generate_summary_node)

    graph.set_entry_point("analyze_lead")

    # The one branch: after analyzing, go to search_suppliers OR
    # skip_supplier_search, based on what decide_if_supplier_search_needed
    # returns. Both eventually feed into generate_summary.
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
