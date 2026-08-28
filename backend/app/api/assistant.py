"""
AI Chat Assistant API.

WHAT MAKES THIS AN "AGENT" AND NOT JUST A CHATBOT? A plain chatbot only
generates text from what it already knows. This assistant can DECIDE
to call one of several tools (app/ai/tools.py: query the lead/supplier
database, do arithmetic, or search our policy documents via RAG)
before answering, and it chooses which tool (if any) to use based on
the user's question - we never hardcode which tool runs for which
question. That decision-making + tool-use loop is what "agent" means
in this project, and it's implemented by chat_with_tools() in
app/ai/llm.py (Phase 7).

This endpoint is intentionally a thin wrapper: all the real logic
(the tool-calling loop, the tools themselves, the RAG search) already
exists from earlier phases. This file's only job is to expose that as
one chat endpoint the frontend can call.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.llm import LLMError, chat_with_tools
from app.ai.tools import TOOL_SCHEMAS, run_tool
from app.database.session import get_db
from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

_SYSTEM_PROMPT = (
    "You are the SalesPilot AI assistant for a sales team. Answer questions about leads, "
    "suppliers, business statistics, and sales policy using the tools available to you - "
    "never guess or invent specific numbers, supplier names, or lead details. If a question "
    "doesn't need a tool (e.g. a general greeting), just answer directly. Keep answers concise.\n\n"
    "IMPORTANT: a lead's own 'industry' field is the buyer's business sector (e.g. 'Construction'), "
    "not the product they want to buy - it will NOT match supplier or product categories. "
    "Before calling search_suppliers or search_products for a specific lead, first call "
    "detect_product_category on that lead's requirement text to get the correct category."
)


@router.post("/chat", response_model=AssistantChatResponse)
def assistant_chat(payload: AssistantChatRequest, db: Session = Depends(get_db)) -> dict:
    def run_tool_fn(name: str, arguments: dict) -> dict:
        # Small adapter: chat_with_tools() only passes (name, arguments),
        # but run_tool() also needs the db session - captured here via
        # closure, the same pattern used in app/ai/graph.py (Phase 9).
        return run_tool(name, arguments, db)

    try:
        answer, tools_used = chat_with_tools(
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": payload.message},
            ],
            tools=TOOL_SCHEMAS,
            run_tool_fn=run_tool_fn,
            max_tool_rounds=6,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return {"answer": answer, "tools_used": tools_used}
