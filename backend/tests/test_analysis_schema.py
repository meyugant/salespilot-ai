"""
Tests for LeadAnalysisLLMOutput (app/schemas/analysis.py) - the
Pydantic schema the LLM's JSON output must match (see app/ai/analysis.py
and Phase 6/8 of the project). These tests don't call the LLM at all;
they just confirm the schema itself accepts valid data and rejects
invalid data, which is the actual safety net structured output relies on.
"""

import pytest
from pydantic import ValidationError

from app.schemas.analysis import LeadAnalysisLLMOutput, ProductCategoryOut


def _valid_analysis_data(**overrides):
    data = {
        "lead_score": 8.6,
        "estimated_deal_value": 700000,
        "requirements": ["Office chairs", "Quantity: 500"],
        "intent": "Bulk procurement",
        "confidence": 0.89,
        "recommended_action": "Contact the buyer within 24 hours",
        "reasoning_summary": "Large quantity and clear budget indicate strong intent.",
        "positive_factors": ["Clear budget", "Large quantity"],
        "concerns": ["Delivery timeline not specified"],
    }
    data.update(overrides)
    return data


def test_valid_analysis_data_is_accepted():
    result = LeadAnalysisLLMOutput.model_validate(_valid_analysis_data())
    assert result.lead_score == 8.6
    assert result.intent == "Bulk procurement"


def test_score_above_ten_is_rejected():
    with pytest.raises(ValidationError):
        LeadAnalysisLLMOutput.model_validate(_valid_analysis_data(lead_score=15))


def test_score_below_zero_is_rejected():
    with pytest.raises(ValidationError):
        LeadAnalysisLLMOutput.model_validate(_valid_analysis_data(lead_score=-1))


def test_confidence_must_be_between_zero_and_one():
    with pytest.raises(ValidationError):
        LeadAnalysisLLMOutput.model_validate(_valid_analysis_data(confidence=1.5))


def test_missing_required_field_is_rejected():
    data = _valid_analysis_data()
    del data["recommended_action"]
    with pytest.raises(ValidationError):
        LeadAnalysisLLMOutput.model_validate(data)


def test_requirements_defaults_to_empty_list_if_omitted():
    data = _valid_analysis_data()
    del data["requirements"]
    result = LeadAnalysisLLMOutput.model_validate(data)
    assert result.requirements == []


def test_product_category_only_accepts_known_categories():
    result = ProductCategoryOut.model_validate({"category": "Office Furniture"})
    assert result.category == "Office Furniture"


def test_product_category_rejects_invented_category():
    # This is the actual safety net from Phase 10: the model cannot
    # return a category that isn't on our fixed list.
    with pytest.raises(ValidationError):
        ProductCategoryOut.model_validate({"category": "Something Made Up"})
