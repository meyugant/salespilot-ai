"""
Sales guidelines Q&A API - powered by RAG (see app/ai/rag.py).

This is a separate, small router (not folded into leads.py) because
it isn't about any specific lead - it's a general "ask a question
about our sales policy documents" feature, reused later by the AI
Assistant (Phase 12) for questions like "what should I do with a
high-priority lead?".
"""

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
