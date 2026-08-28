"""
Lead CRUD API.

Plain FastAPI + SQLAlchemy, no AI in this file (analysis lives in a
separate router added in Phase 6). This is deliberate: "create/read a
lead" is a normal CRUD operation and does not need an LLM at all -
the AI only gets involved once the user clicks "Analyze Lead".
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.ai.analysis import AnalysisError, analyze_lead
from app.ai.graph import run_lead_workflow
from app.ai.supplier_recommendation import RecommendationError, recommend_suppliers
from app.database.session import get_db
from app.models.lead import Lead, LeadPriority, LeadStatus
from app.models.lead_analysis import LeadAnalysis
from app.schemas.analysis import LeadAnalysisOut, LeadWorkflowOut, SupplierRecommendationOut
from app.schemas.lead import LeadCreate, LeadListResponse, LeadOut
from app.services.lead_scoring import priority_from_score

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.post("", response_model=LeadOut, status_code=201)
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)) -> Lead:
    lead = Lead(**payload.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.get("", response_model=LeadListResponse)
def list_leads(
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    industry: str | None = None,
    location: str | None = None,
    priority: LeadPriority | None = None,
    status: LeadStatus | None = None,
    search: str | None = Query(default=None, description="Matches company name or requirement text"),
) -> dict:
    query = db.query(Lead)

    if industry:
        query = query.filter(Lead.industry == industry)
    if location:
        query = query.filter(Lead.location == location)
    if priority:
        query = query.filter(Lead.priority == priority)
    if status:
        query = query.filter(Lead.status == status)
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Lead.company_name.ilike(pattern), Lead.requirement.ilike(pattern)))

    total = query.with_entities(func.count(Lead.id)).scalar()
    items = (
        query.order_by(Lead.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead(lead_id: int, db: Session = Depends(get_db)) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found")
    return lead


@router.post("/{lead_id}/analyze", response_model=LeadAnalysisOut)
def analyze_lead_endpoint(lead_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Runs the AI analysis workflow for one lead (see app/ai/analysis.py)
    and persists the result. This is the one place in the app where the
    LLM actually gets called for a lead - everything else (list, filter,
    search) is plain database querying.

    Re-running this on an already-analyzed lead overwrites its previous
    analysis (one row per lead in lead_analysis - see the unique
    constraint on lead_id in the model), matching how a salesperson
    would want to refresh the AI's take after adding new information.
    """
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found")

    try:
        result = analyze_lead(lead)
    except AnalysisError as exc:
        # 502 = "we're a valid gateway, but the upstream service (the LLM) failed"
        raise HTTPException(status_code=502, detail=str(exc))

    priority = priority_from_score(result.lead_score)

    # Deterministic Python code decides the priority label from the
    # score (app/services/lead_scoring.py) - the LLM never sets priority
    # directly, so score and priority can never disagree with each other.
    lead.lead_score = result.lead_score
    lead.priority = priority
    lead.status = LeadStatus.ANALYZED

    existing = db.query(LeadAnalysis).filter(LeadAnalysis.lead_id == lead_id).first()
    if existing is None:
        existing = LeadAnalysis(lead_id=lead_id)
        db.add(existing)

    existing.lead_score = result.lead_score
    existing.priority = priority.value
    existing.estimated_deal_value = result.estimated_deal_value
    existing.requirements = result.requirements
    existing.intent = result.intent
    existing.confidence = result.confidence
    existing.recommended_action = result.recommended_action
    existing.reasoning_summary = result.reasoning_summary
    existing.positive_factors = result.positive_factors
    existing.concerns = result.concerns

    db.commit()
    db.refresh(existing)
    return existing


@router.post("/{lead_id}/workflow", response_model=LeadWorkflowOut)
def run_lead_workflow_endpoint(lead_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Runs the LangGraph workflow for one lead (see app/ai/graph.py):
    analyze -> decide if suppliers are worth searching for -> search
    (or skip) -> generate one combined summary.

    This is a separate endpoint from POST /analyze on purpose: /analyze
    is the plain structured-analysis feature (Phase 6/8), while this
    endpoint demonstrates the LangGraph multi-step workflow (Phase 9).
    Both use the same underlying analyze_lead() function, so running
    this also updates the lead's score/priority like /analyze does.
    """
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found")

    result = run_lead_workflow(lead, db)

    if result["error"] or result["analysis"] is None:
        raise HTTPException(status_code=502, detail=result["error"] or "Workflow failed to produce an analysis.")

    analysis = result["analysis"]
    priority = priority_from_score(analysis.lead_score)

    # Same persistence as /analyze, so the Leads list/detail pages
    # reflect the latest score regardless of which endpoint was used.
    lead.lead_score = analysis.lead_score
    lead.priority = priority
    lead.status = LeadStatus.ANALYZED

    existing = db.query(LeadAnalysis).filter(LeadAnalysis.lead_id == lead_id).first()
    if existing is None:
        existing = LeadAnalysis(lead_id=lead_id)
        db.add(existing)

    existing.lead_score = analysis.lead_score
    existing.priority = priority.value
    existing.estimated_deal_value = analysis.estimated_deal_value
    existing.requirements = analysis.requirements
    existing.intent = analysis.intent
    existing.confidence = analysis.confidence
    existing.recommended_action = analysis.recommended_action
    existing.reasoning_summary = analysis.reasoning_summary
    existing.positive_factors = analysis.positive_factors
    existing.concerns = analysis.concerns

    db.commit()

    return {
        "lead_id": lead_id,
        "lead_score": analysis.lead_score,
        "priority": priority.value,
        "needs_suppliers": result["needs_suppliers"],
        "suppliers": result["suppliers"],
        "summary": result["summary"],
    }


@router.post("/{lead_id}/recommend-suppliers", response_model=SupplierRecommendationOut)
def recommend_suppliers_endpoint(lead_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Runs the supplier recommendation pipeline (see app/ai/supplier_recommendation.py):
    detect the lead's product category -> search real suppliers in that
    category/location -> explain the results using only real data.

    This is more accurate than the plain location-based supplier lists
    shown elsewhere (LeadDetail page, the LangGraph workflow) because it
    first figures out WHAT the lead actually wants to buy.
    """
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found")

    try:
        result = recommend_suppliers(lead, db)
    except RecommendationError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return {
        "lead_id": lead_id,
        "detected_category": result["detected_category"],
        "suppliers": result["suppliers"],
        "explanation": result["explanation"],
    }


@router.get("/{lead_id}/analysis", response_model=LeadAnalysisOut)
def get_lead_analysis(lead_id: int, db: Session = Depends(get_db)) -> LeadAnalysis:
    analysis = db.query(LeadAnalysis).filter(LeadAnalysis.lead_id == lead_id).first()
    if analysis is None:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} has not been analyzed yet")
    return analysis
