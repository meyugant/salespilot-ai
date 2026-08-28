"""
Analytics overview API.

Plain SQL aggregation (COUNT, AVG, SUM, GROUP BY) via SQLAlchemy - no
LLM involved. This is the "use normal software when normal software
is better" principle from the project brief: counting leads by
priority is a deterministic database question, not something an LLM
should be asked to compute. The AI Assistant (Phase 12) calls this
same kind of safe, predefined logic instead of writing its own SQL.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.lead import Lead, LeadPriority

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)) -> dict:
    total_leads = db.query(func.count(Lead.id)).scalar() or 0

    priority_counts = dict(
        db.query(Lead.priority, func.count(Lead.id)).group_by(Lead.priority).all()
    )
    high = priority_counts.get(LeadPriority.HIGH, 0)
    medium = priority_counts.get(LeadPriority.MEDIUM, 0)
    low = priority_counts.get(LeadPriority.LOW, 0)

    avg_score = db.query(func.avg(Lead.lead_score)).filter(Lead.lead_score.isnot(None)).scalar()
    total_deal_value = db.query(func.sum(Lead.budget)).filter(Lead.budget.isnot(None)).scalar()

    by_industry = dict(db.query(Lead.industry, func.count(Lead.id)).group_by(Lead.industry).all())
    by_location = dict(db.query(Lead.location, func.count(Lead.id)).group_by(Lead.location).all())

    # Deal value by industry (only counting leads with a stated budget) -
    # answers "which industry has the highest potential deal value?",
    # a question the AI Assistant (Phase 12) couldn't answer before this
    # was added, since get_business_statistics only had a per-industry
    # lead COUNT, not a deal value breakdown.
    deal_value_by_industry = dict(
        db.query(Lead.industry, func.sum(Lead.budget))
        .filter(Lead.budget.isnot(None))
        .group_by(Lead.industry)
        .all()
    )

    return {
        "total_leads": total_leads,
        "high_priority": high,
        "medium_priority": medium,
        "low_priority": low,
        "avg_lead_score": round(avg_score, 1) if avg_score is not None else None,
        "total_potential_deal_value": round(total_deal_value, 2) if total_deal_value else 0,
        "leads_by_industry": by_industry,
        "leads_by_location": by_location,
        "deal_value_by_industry": {k: round(v, 2) for k, v in deal_value_by_industry.items()},
    }
