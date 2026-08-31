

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

    category = detect_product_category(lead.requirement)

    search_category = None if category == "Unknown" else category
    search_result = search_suppliers(db, industry=search_category, location=lead.location, max_results=3)
    suppliers = search_result["suppliers"]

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
