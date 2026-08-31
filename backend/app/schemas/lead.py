from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.lead import LeadPriority, LeadStatus


class LeadCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    contact_name: str | None = Field(default=None, max_length=150)
    industry: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=100)
    requirement: str = Field(min_length=1)
    budget: float | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, ge=0)
    additional_info: str | None = None


class LeadOut(BaseModel):
    id: int
    company_name: str
    contact_name: str | None
    industry: str
    location: str
    requirement: str
    budget: float | None
    quantity: int | None
    additional_info: str | None
    lead_score: float | None
    priority: LeadPriority | None
    status: LeadStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadListResponse(BaseModel):
    items: list[LeadOut]
    total: int
    page: int
    page_size: int
