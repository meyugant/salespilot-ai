"""
Pydantic schemas for leads.

These are the "shape contracts" for the API: FastAPI uses them to
validate incoming request bodies (reject bad input before it ever
touches the database) and to serialize outgoing responses to JSON.
Separate from the SQLAlchemy model (app/models/lead.py) on purpose -
the DB model describes storage, these describe the wire format.
"""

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

    # Lets Pydantic build this schema directly from a SQLAlchemy ORM object
    # (lead.id, lead.company_name, ...) instead of requiring a dict first.
    model_config = ConfigDict(from_attributes=True)


class LeadListResponse(BaseModel):
    items: list[LeadOut]
    total: int
    page: int
    page_size: int
