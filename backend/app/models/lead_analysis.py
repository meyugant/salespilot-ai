"""
LeadAnalysis model.

Stores the structured output produced by the AI workflow (added in
Phase 6). Kept as its own table (not extra columns on Lead) because it
holds an evolving, more free-form record of *why* the AI produced a
score - reasoning text, extracted requirement list, recommended action -
which is conceptually different from the lead's own core fields.
"""

from datetime import datetime

from sqlalchemy import ARRAY, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class LeadAnalysis(Base):
    __tablename__ = "lead_analysis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), unique=True, index=True)

    lead_score: Mapped[float] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(10))
    estimated_deal_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    requirements: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    intent: Mapped[str | None] = mapped_column(String(200), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0)

    recommended_action: Mapped[str] = mapped_column(Text)
    reasoning_summary: Mapped[str] = mapped_column(Text)
    positive_factors: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    concerns: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lead = relationship("Lead", back_populates="analysis")
