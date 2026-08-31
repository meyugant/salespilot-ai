"""
Deterministic lead scoring rules.

"""

from app.models.lead import LeadPriority

HIGH_THRESHOLD = 8.0
MEDIUM_THRESHOLD = 5.0


def priority_from_score(score: float) -> LeadPriority:
    if score >= HIGH_THRESHOLD:
        return LeadPriority.HIGH
    if score >= MEDIUM_THRESHOLD:
        return LeadPriority.MEDIUM
    return LeadPriority.LOW
