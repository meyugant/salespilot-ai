"""
Deterministic lead scoring rules.

Plain Python, no AI here on purpose. The LLM (see app/ai/analysis.py)
reasons about the lead's content and produces a numeric lead_score.
But turning that score into a HIGH/MEDIUM/LOW priority label is a pure
lookup against fixed thresholds - there's nothing for an LLM to add by
doing that step itself, and letting Python do it guarantees the score
and the priority label can never contradict each other (which could
happen if we asked the LLM to output both separately).

This is the "use normal software when normal software is better"
principle from the project brief: classification-by-threshold is
classic deterministic code, not a reasoning task.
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
