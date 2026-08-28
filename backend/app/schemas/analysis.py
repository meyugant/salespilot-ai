"""
Pydantic schema for the AI's structured lead analysis output.

This is the contract between "free-form LLM text" and "data our app
can trust". We ask the model to return JSON matching this shape, then
validate it with LeadAnalysisLLMOutput.model_validate_json(...). If the
model's JSON doesn't match this schema (wrong types, missing required
fields, score out of range), Pydantic raises a ValidationError instead
of letting bad data flow into the database - see app/ai/analysis.py for
what happens next (one retry, then a clear error).

Why not just trust free-form text? An LLM asked to "give a lead score"
in prose might say "around 8, maybe higher" - not something a database
column or a UI progress bar can use. Structured output forces the model
to commit to a specific, typed, validated shape every time.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# The exact product categories that exist in our supplier/product data
# (see app/services/seed.py's PRODUCTS_BY_CATEGORY). Using Literal here
# means Pydantic will REJECT any category the model invents that isn't
# on this list - the model can only pick one of these, or "Unknown".
PRODUCT_CATEGORIES = [
    "Office Furniture",
    "IT Hardware",
    "Networking Equipment",
    "Printers",
    "Packaging",
    "Industrial Equipment",
    "Unknown",
]


class ProductCategoryOut(BaseModel):
    """
    Output of the small "which product category is this lead about?"
    step used by the supplier recommendation feature (app/ai/supplier_recommendation.py).
    Kept as its own tiny schema/call instead of cramming it into the
    main lead analysis - it's a different, simpler question ("what are
    they buying?" vs "how good is this lead?") and keeping it separate
    makes each prompt easier to read and reason about.
    """

    category: Literal[
        "Office Furniture",
        "IT Hardware",
        "Networking Equipment",
        "Printers",
        "Packaging",
        "Industrial Equipment",
        "Unknown",
    ] = Field(description="Best matching product category, or 'Unknown' if none fit")


class LeadAnalysisLLMOutput(BaseModel):
    """Exactly what we ask the LLM to produce, and validate that it did."""

    lead_score: float = Field(ge=0, le=10, description="Overall lead quality score, 0-10")
    estimated_deal_value: float | None = Field(
        default=None, ge=0, description="Estimated deal value in INR, or null if not estimable"
    )
    requirements: list[str] = Field(
        default_factory=list, description="Short bullet-point extracted requirements, e.g. 'Office chairs', 'Quantity: 500'"
    )
    intent: str = Field(description="Short phrase describing the buyer's intent, e.g. 'Bulk procurement'")
    confidence: float = Field(ge=0, le=1, description="Model's confidence in this analysis, 0-1")
    recommended_action: str = Field(description="One concrete next action a salesperson should take")
    reasoning_summary: str = Field(description="1-2 sentence explanation of why this score was given")
    positive_factors: list[str] = Field(
        default_factory=list, description="Short bullet points supporting a higher score, e.g. 'Clearly defined budget'"
    )
    concerns: list[str] = Field(
        default_factory=list, description="Short bullet points that are potential concerns, e.g. 'Delivery timeline not specified'"
    )


class SupplierRecommendationOut(BaseModel):
    """
    Response shape for POST /api/leads/{id}/recommend-suppliers
    (see app/ai/supplier_recommendation.py). detected_category is shown
    in the UI so it's clear WHY these particular suppliers were picked.
    """

    lead_id: int
    detected_category: str
    suppliers: list[dict]
    explanation: str


class LeadWorkflowSupplierOut(BaseModel):
    """One supplier as returned inside a workflow result (see app/ai/graph.py)."""

    id: int
    name: str
    location: str
    rating: float


class LeadWorkflowOut(BaseModel):
    """
    Response shape for the LangGraph workflow endpoint (POST
    /api/leads/{id}/workflow). Separate from LeadAnalysisOut because the
    workflow returns extra fields (which suppliers it found, one final
    plain-English summary) that the plain /analyze endpoint doesn't.
    """

    lead_id: int
    lead_score: float
    priority: str
    needs_suppliers: bool
    suppliers: list[LeadWorkflowSupplierOut]
    summary: str


class LeadAnalysisOut(BaseModel):
    """API response shape for a saved analysis (includes the priority
    label Python derives from the score - see app/services/lead_scoring.py)."""

    lead_id: int
    lead_score: float
    priority: str
    estimated_deal_value: float | None
    requirements: list[str]
    intent: str | None
    confidence: float
    recommended_action: str
    reasoning_summary: str
    positive_factors: list[str]
    concerns: list[str]

    model_config = ConfigDict(from_attributes=True)
