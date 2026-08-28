"""
Supplier recommendation.

WHAT THIS FEATURE DOES: given a lead, recommend real suppliers from
our database that can fulfil it, and explain why - instead of the
LeadDetail page's earlier "just show suppliers in the same city"
matching (Phase 4) or the LangGraph workflow's still-fairly-basic
location-only search (Phase 9).

THE PROBLEM THIS SOLVES: Lead.industry is a business SECTOR (e.g.
"Construction", "Retail" - what business the buyer is in). Supplier.industry
is a product CATEGORY (e.g. "Office Furniture", "Printers" - what the
supplier sells). Those are two different things and almost never match
as plain text. So to find suppliers that actually make sense for a
lead, we first need to figure out WHAT PRODUCT the lead is asking for,
not what business sector they're in.

THE THREE STEPS (this is the actual "recommendation" pipeline):

1. CATEGORY EXTRACTION (small LLM call) - read the lead's free-text
   requirement ("Need 500 office chairs for a new office") and pick
   the matching product category ("Office Furniture") from our fixed
   list. This is the one thing an LLM is good at that plain code isn't -
   understanding loosely-worded English and matching it to a category.

2. DATABASE SEARCH (plain Python, no AI) - once we know the category,
   search_suppliers()/search_products() (Phase 7 tools) run a normal
   SQL query for real suppliers in that category and location. No
   guessing, no hallucinated supplier names - just a WHERE clause.

3. EXPLANATION (LLM call, but grounded in real data) - hand the LLM the
   REAL supplier rows we just found and ask it to explain, in plain
   English, why they're a good fit (rating, MOQ, delivery time). The
   LLM is not allowed to invent suppliers here - it only gets to talk
   about the ones the database search actually returned.
"""

from langchain_openai import ChatOpenAI
from sqlalchemy.orm import Session

from app.ai.llm import chat
from app.ai.prompts import CATEGORY_EXTRACTION_PROMPT, build_category_extraction_user_prompt
from app.ai.tools import search_suppliers
from app.core.config import settings
from app.models.lead import Lead
from app.schemas.analysis import ProductCategoryOut


class RecommendationError(Exception):
    """Raised when the recommendation pipeline can't complete (LLM call
    failed, or category extraction returned an invalid value)."""


# Step 1's model: small max_tokens is fine here because the answer is
# just one word from a fixed list, not a paragraph - much less
# "thinking" room needed than the full lead analysis in analysis.py.
_category_llm = ChatOpenAI(
    model=settings.llm_model,
    api_key=settings.nvidia_api_key,
    base_url=settings.llm_base_url,
    temperature=0,
    max_tokens=1000,
    timeout=30,
)
_category_structured_llm = _category_llm.with_structured_output(ProductCategoryOut, method="json_mode")
_category_chain = CATEGORY_EXTRACTION_PROMPT | _category_structured_llm


def detect_product_category(requirement: str) -> str:
    """Step 1: ask the LLM which product category this requirement is about."""
    try:
        result = _category_chain.invoke({"question": build_category_extraction_user_prompt(requirement)})
    except Exception as exc:
        raise RecommendationError(f"Could not detect product category: {exc}") from exc
    return result.category


def recommend_suppliers(lead: Lead, db: Session) -> dict:
    """
    Runs the full 3-step pipeline for one lead and returns:
      {"detected_category": str, "suppliers": [...], "explanation": str}
    """
    if not settings.nvidia_api_key:
        raise RecommendationError(
            "NVIDIA_API_KEY is not set. Add it to backend/.env "
            "(get a free key from https://build.nvidia.com)."
        )

    # Step 1: figure out what product category this lead is actually about.
    category = detect_product_category(lead.requirement)

    # Step 2: plain database search - no AI, just a normal query. If we
    # couldn't detect a category, fall back to searching by location only
    # (same behaviour the LeadDetail page already used before this phase).
    search_category = None if category == "Unknown" else category
    search_result = search_suppliers(db, industry=search_category, location=lead.location, max_results=3)
    suppliers = search_result["suppliers"]

    # Step 3: explain the (real) results in plain English. If there are
    # no suppliers to explain, skip the LLM call entirely - there's
    # nothing real for it to talk about, and we don't want it inventing
    # a supplier just to have something to say.
    if not suppliers:
        explanation = (
            f"No suppliers were found for category '{category}' in {lead.location}. "
            "Try a different location or check the supplier database."
        )
        return {"detected_category": category, "suppliers": suppliers, "explanation": explanation}

    supplier_lines = "\n".join(
        f"- {s['name']}: rating {s['rating']}/5, MOQ {s['minimum_order_quantity']} units, "
        f"delivery {s['average_delivery_days']} days, bulk discount {s['bulk_discount_percent']}%"
        for s in suppliers
    )
    prompt = (
        f"A sales lead needs: {lead.requirement} (category: {category}, location: {lead.location}).\n\n"
        f"Here are the real matching suppliers from our database:\n{supplier_lines}\n\n"
        "In 2-3 sentences, explain which of these suppliers looks like the best fit and why, "
        "based only on the rating/MOQ/delivery/discount numbers above. Do not mention any "
        "supplier that isn't in this list."
    )
    explanation = chat(
        [
            {
                "role": "system",
                "content": "You are a sales assistant explaining supplier search results using only the real data given to you.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=1500,
    )

    return {"detected_category": category, "suppliers": suppliers, "explanation": explanation}
