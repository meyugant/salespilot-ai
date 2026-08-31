"""
Pydantic schema for the AI's structured lead analysis output.

"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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

    lead_id: int
    detected_category: str
    suppliers: list[dict]
    explanation: str


class LeadWorkflowSupplierOut(BaseModel):
    id: int
    name: str
    location: str
    rating: float


class LeadWorkflowOut(BaseModel):

    lead_id: int
    lead_score: float
    priority: str
    needs_suppliers: bool
    suppliers: list[LeadWorkflowSupplierOut]
    summary: str


class LeadAnalysisOut(BaseModel):
    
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
