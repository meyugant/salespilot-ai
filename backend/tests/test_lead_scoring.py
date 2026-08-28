"""
Tests for priority_from_score() (app/services/lead_scoring.py).

Pure Python, no database or LLM needed - just checks the score
thresholds are applied correctly at and around their boundaries.
"""

from app.models.lead import LeadPriority
from app.services.lead_scoring import priority_from_score


def test_score_at_or_above_eight_is_high():
    assert priority_from_score(8.0) == LeadPriority.HIGH
    assert priority_from_score(10.0) == LeadPriority.HIGH
    assert priority_from_score(9.6) == LeadPriority.HIGH


def test_score_between_five_and_eight_is_medium():
    assert priority_from_score(5.0) == LeadPriority.MEDIUM
    assert priority_from_score(7.9) == LeadPriority.MEDIUM


def test_score_below_five_is_low():
    assert priority_from_score(4.9) == LeadPriority.LOW
    assert priority_from_score(0.0) == LeadPriority.LOW


def test_boundary_just_below_high_threshold_is_medium():
    # 7.99 should NOT count as HIGH - confirms the boundary is >= 8.0, not > 7.9.
    assert priority_from_score(7.99) == LeadPriority.MEDIUM
