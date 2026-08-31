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
