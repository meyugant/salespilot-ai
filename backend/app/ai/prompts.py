from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from app.models.lead import Lead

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
    return f'What product category best matches this requirement?\n\n"{requirement}"'


CATEGORY_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessage(content=f"{_THINKING_OFF_DIRECTIVE}\n\n{CATEGORY_EXTRACTION_SYSTEM_PROMPT}"),
        ("user", "{question}"),
    ]
)

LEAD_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessage(content=f"{_THINKING_OFF_DIRECTIVE}\n\n{LEAD_ANALYSIS_SYSTEM_PROMPT}"),
        ("user", "{question}"),
    ]
)
