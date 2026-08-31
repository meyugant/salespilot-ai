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
