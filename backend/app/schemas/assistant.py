"""Pydantic schemas for the AI Assistant chat endpoint."""

from pydantic import BaseModel


class AssistantChatRequest(BaseModel):
    message: str


class AssistantChatResponse(BaseModel):
    answer: str
    tools_used: list[str]
