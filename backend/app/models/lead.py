"""
Lead model.

Plain SQLAlchemy (normal code, no AI). A "lead" is one row per incoming
business enquiry. status/priority are Python enums mapped to Postgres
enum types, so the database itself rejects invalid values instead of
relying on application code to catch typos.
"""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class LeadStatus(str, enum.Enum):
    NEW = "NEW"
    ANALYZED = "ANALYZED"
    CONTACTED = "CONTACTED"
    WON = "WON"
    LOST = "LOST"


class LeadPriority(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    company_name: Mapped[str] = mapped_column(String(200), index=True)
    contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    industry: Mapped[str] = mapped_column(String(100), index=True)
    location: Mapped[str] = mapped_column(String(100), index=True)

    requirement: Mapped[str] = mapped_column(Text)
    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    additional_info: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Set once /analyze has run. Nullable because a brand new lead has no score yet.
    lead_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    priority: Mapped[LeadPriority | None] = mapped_column(
        Enum(LeadPriority, name="lead_priority"), nullable=True, index=True
    )

    status: Mapped[LeadStatus] = mapped_column(
        Enum(LeadStatus, name="lead_status"), default=LeadStatus.NEW, index=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # One lead -> one (latest) AI analysis record. Re-analyzing overwrites it.
    analysis = relationship("LeadAnalysis", back_populates="lead", uselist=False, cascade="all, delete-orphan")

    # Indexes on industry/location/status/priority above: the Leads page
    # filters by exactly these columns, so Postgres can use an index scan
    # instead of a full table scan once the leads table grows past a
    # trivial number of rows.
