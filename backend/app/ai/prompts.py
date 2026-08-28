"""
Prompt templates for lead analysis.

WHAT IS A "PROMPT TEMPLATE"? It's just a reusable prompt with blanks
that get filled in at call time - the same idea as an f-string, but
built with LangChain's ChatPromptTemplate class so it plugs directly
into the LangChain code in app/ai/analysis.py (LangChain expects its
own template objects, not raw Python strings, when you build a chain
with the `|` operator - see analysis.py for what a "chain" is).

We keep the actual wording in this file (not analysis.py) so the
prompt text can be tweaked without touching the calling code.
"""

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from app.models.lead import Lead

# Our chosen model can show its internal "thinking" before the final
# answer (see app/ai/llm.py). This one-line instruction turns that off
# so we get a clean, direct answer instead of a wall of scratch-work.
_THINKING_OFF_DIRECTIVE = "detailed thinking off"

LEAD_ANALYSIS_SYSTEM_PROMPT = """You are a B2B sales intelligence assistant. You analyze incoming \
business leads for a sales team and produce an honest, well-reasoned assessment.

Score leads using these factors:
- Budget: larger, clearly stated budgets suggest stronger intent.
- Quantity: larger order quantities suggest bulk/business procurement, not casual inquiry.
- Requirement clarity: specific, detailed requirements score higher than vague ones.
- Completeness: leads missing budget, quantity, or key details should be scored lower \
and the missing information should be listed as a concern.
- Purchase intent: language suggesting an active, funded buying decision scores higher \
than casual browsing or research.
- Industry/location fit: note this factually, don't invent fit that isn't there.

Score from 0 (very weak lead) to 10 (excellent, ready-to-close lead). Be honest: most \
average leads should score in the 4-7 range, not 8+. Reserve 8+ for leads with a clear \
budget, meaningful quantity, and unambiguous intent.

Respond with ONLY a single valid JSON object (no markdown, no commentary, no code fences) \
matching exactly this shape:
{
  "lead_score": <number 0-10>,
  "estimated_deal_value": <number in INR, or null if not estimable>,
  "requirements": ["<short requirement bullet>", ...],
  "intent": "<short phrase, e.g. 'Bulk procurement'>",
  "confidence": <number 0-1>,
  "recommended_action": "<one concrete next action for a salesperson>",
  "reasoning_summary": "<1-2 sentence explanation of the score>",
  "positive_factors": ["<short bullet>", ...],
  "concerns": ["<short bullet>", ...]
}"""


def build_lead_analysis_user_prompt(lead: Lead) -> str:
    """
    Turns one Lead row into the text block the LLM analyzes. Kept as a
    plain f-string - simple, readable, and easy to see exactly what data
    the model receives (important for the "no hallucinated context"
    debugging story: if a field is missing here, the model was never
    given it, and can't have used it).
    """
    lines = [
        f"Company: {lead.company_name}",
        f"Industry: {lead.industry}",
        f"Location: {lead.location}",
        f"Requirement: {lead.requirement}",
        f"Budget: {'INR ' + str(lead.budget) if lead.budget else 'Not specified'}",
        f"Quantity: {lead.quantity if lead.quantity else 'Not specified'}",
    ]
    if lead.additional_info:
        lines.append(f"Additional information: {lead.additional_info}")

    return "Analyze this lead:\n\n" + "\n".join(lines)


CATEGORY_EXTRACTION_SYSTEM_PROMPT = """You classify a business lead's requirement text into exactly \
one product category from this fixed list: Office Furniture, IT Hardware, Networking Equipment, \
Printers, Packaging, Industrial Equipment. If the requirement doesn't clearly match any of these, \
respond with "Unknown". Do not invent a category that isn't on this list."""


def build_category_extraction_user_prompt(requirement: str) -> str:
    """Turns a lead's free-text requirement into the question for the
    category-extraction step (see app/ai/supplier_recommendation.py)."""
    return f'What product category best matches this requirement?\n\n"{requirement}"'


CATEGORY_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessage(content=f"{_THINKING_OFF_DIRECTIVE}\n\n{CATEGORY_EXTRACTION_SYSTEM_PROMPT}"),
        ("user", "{question}"),
    ]
)


# The LangChain prompt template used by app/ai/analysis.py.
#
# Note: the system message is passed as a plain SystemMessage, not a
# templated ("system", "...") tuple. That's because our system prompt
# text above contains literal { } characters (the example JSON shape),
# and ChatPromptTemplate would otherwise try to treat "{lead_score}"
# etc. as a variable to fill in and crash with a "missing variable"
# error. Only the user message actually needs a variable ({question}),
# so only that part uses the templated tuple form.
LEAD_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessage(content=f"{_THINKING_OFF_DIRECTIVE}\n\n{LEAD_ANALYSIS_SYSTEM_PROMPT}"),
        ("user", "{question}"),
    ]
)
