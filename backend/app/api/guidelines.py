from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ai.rag import RAGError, answer_question

router = APIRouter(prefix="/api/guidelines", tags=["guidelines"])


class GuidelineQuestion(BaseModel):
    question: str


class GuidelineAnswer(BaseModel):
    answer: str
    sources: list[str]


@router.post("/ask", response_model=GuidelineAnswer)
def ask_guidelines(payload: GuidelineQuestion) -> dict:
    try:
        return answer_question(payload.question)
    except RAGError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
