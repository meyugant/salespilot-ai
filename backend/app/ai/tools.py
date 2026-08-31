from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.lead import Lead
from app.models.product import Product
from app.models.supplier import Supplier


def search_suppliers(db: Session, industry: str | None = None, location: str | None = None, max_results: int = 5) -> dict:
    """Find suppliers, optionally filtered by industry/category and location."""
    query = db.query(Supplier)
    if industry:
        query = query.filter(Supplier.industry.ilike(f"%{industry}%"))
    if location:
        query = query.filter(Supplier.location.ilike(f"%{location}%"))

    suppliers = query.order_by(Supplier.rating.desc()).limit(max_results).all()

    return {
        "count": len(suppliers),
        "suppliers": [
            {
                "id": s.id,
                "name": s.name,
                "industry": s.industry,
                "location": s.location,
                "rating": s.rating,
                "minimum_order_quantity": s.minimum_order_quantity,
                "average_delivery_days": s.average_delivery_days,
                "bulk_discount_percent": s.bulk_discount_percent,
            }
            for s in suppliers
        ],
    }


def search_products(db: Session, category: str | None = None, max_price: float | None = None, max_results: int = 5) -> dict:
    """Find products, optionally filtered by category and a maximum price."""
    query = db.query(Product).filter(Product.availability.is_(True))
    if category:
        query = query.filter(Product.category.ilike(f"%{category}%"))
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    products = query.order_by(Product.price).limit(max_results).all()

    return {
        "count": len(products),
        "products": [
            {
                "id": p.id,
                "name": p.name,
                "category": p.category,
                "price": p.price,
                "supplier_id": p.supplier_id,
                "minimum_order_quantity": p.minimum_order_quantity,
            }
            for p in products
        ],
    }


def get_lead_details(db: Session, lead_id: int) -> dict:
    """Look up one lead's full details by its ID."""
    lead = db.get(Lead, lead_id)
    if lead is None:
        return {"error": f"No lead found with id {lead_id}"}

    return {
        "id": lead.id,
        "company_name": lead.company_name,
        "industry": lead.industry,
        "location": lead.location,
        "requirement": lead.requirement,
        "budget": lead.budget,
        "quantity": lead.quantity,
        "lead_score": lead.lead_score,
        "priority": lead.priority.value if lead.priority else None,
        "status": lead.status.value,
    }


def get_supplier_details(db: Session, supplier_id: int) -> dict:
    """Look up one supplier's full details, including the products they sell."""
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        return {"error": f"No supplier found with id {supplier_id}"}

    return {
        "id": supplier.id,
        "name": supplier.name,
        "industry": supplier.industry,
        "location": supplier.location,
        "rating": supplier.rating,
        "minimum_order_quantity": supplier.minimum_order_quantity,
        "average_delivery_days": supplier.average_delivery_days,
        "bulk_discount_percent": supplier.bulk_discount_percent,
        "products": [{"id": p.id, "name": p.name, "price": p.price} for p in supplier.products],
    }


def calculate_deal_value(budget: float | None = None, unit_price: float | None = None, quantity: int | None = None) -> dict:
    """
    Calculate an estimated deal value. Pure arithmetic, no database -
    this is exactly the kind of "simple math" the project brief says an
    LLM should never be trusted to do itself. If a budget is given, we
    use it directly. Otherwise we estimate from unit_price * quantity.
    """
    if budget is not None:
        return {"estimated_deal_value": round(budget, 2), "method": "used stated budget directly"}

    if unit_price is not None and quantity is not None:
        return {
            "estimated_deal_value": round(unit_price * quantity, 2),
            "method": f"unit_price ({unit_price}) x quantity ({quantity})",
        }

    return {"error": "Need either a budget, or both unit_price and quantity, to calculate a deal value."}


def search_leads(
    db: Session,
    priority: str | None = None,
    location: str | None = None,
    industry: str | None = None,
    min_score: float | None = None,
    max_results: int = 5,
) -> dict:
    query = db.query(Lead)
    if priority:
        query = query.filter(Lead.priority == priority.upper())
    if location:
        query = query.filter(Lead.location.ilike(f"%{location}%"))
    if industry:
        query = query.filter(Lead.industry.ilike(f"%{industry}%"))
    if min_score is not None:
        query = query.filter(Lead.lead_score >= min_score)

    leads = query.order_by(Lead.lead_score.desc().nullslast()).limit(max_results).all()

    return {
        "count": len(leads),
        "leads": [
            {
                "id": l.id,
                "company_name": l.company_name,
                "industry": l.industry,
                "location": l.location,
                "requirement": l.requirement,
                "budget": l.budget,
                "lead_score": l.lead_score,
                "priority": l.priority.value if l.priority else None,
                "status": l.status.value,
            }
            for l in leads
        ],
    }


def detect_product_category(requirement_text: str) -> dict:
    from app.ai.supplier_recommendation import RecommendationError
    from app.ai.supplier_recommendation import detect_product_category as _detect

    try:
        category = _detect(requirement_text)
    except RecommendationError as exc:
        return {"error": str(exc)}
    return {"category": category}


def search_sales_guidelines(question: str) -> dict:
    from app.ai.rag import RAGError, answer_question  # imported here to avoid a circular import with rag.py

    try:
        result = answer_question(question)
    except RAGError as exc:
        return {"error": str(exc)}
    return result


def get_business_statistics(db: Session) -> dict:
    total = db.query(func.count(Lead.id)).scalar() or 0
    by_priority = dict(db.query(Lead.priority, func.count(Lead.id)).group_by(Lead.priority).all())
    avg_score = db.query(func.avg(Lead.lead_score)).filter(Lead.lead_score.isnot(None)).scalar()
    total_budget = db.query(func.sum(Lead.budget)).filter(Lead.budget.isnot(None)).scalar()
    by_industry = dict(db.query(Lead.industry, func.count(Lead.id)).group_by(Lead.industry).all())
    deal_value_by_industry = dict(
        db.query(Lead.industry, func.sum(Lead.budget)).filter(Lead.budget.isnot(None)).group_by(Lead.industry).all()
    )

    top_industry_by_count = max(by_industry, key=by_industry.get) if by_industry else None
    top_industry_by_deal_value = max(deal_value_by_industry, key=deal_value_by_industry.get) if deal_value_by_industry else None

    return {
        "total_leads": total,
        "high_priority_count": by_priority.get("HIGH", 0),
        "medium_priority_count": by_priority.get("MEDIUM", 0),
        "low_priority_count": by_priority.get("LOW", 0),
        "average_lead_score": round(avg_score, 2) if avg_score is not None else None,
        "total_potential_deal_value": round(total_budget, 2) if total_budget else 0,
        "top_industry_by_lead_count": top_industry_by_count,
        "top_industry_by_potential_deal_value": top_industry_by_deal_value,
        "potential_deal_value_by_industry": {k: round(v, 2) for k, v in deal_value_by_industry.items()},
    }


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_suppliers",
            "description": "Search the supplier database by industry/category and/or location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "industry": {"type": "string", "description": "Industry or category, e.g. 'Office Furniture'"},
                    "location": {"type": "string", "description": "City, e.g. 'Mumbai'"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search the product catalog by category and/or maximum price.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Product category, e.g. 'Office Furniture'"},
                    "max_price": {"type": "number", "description": "Maximum price per unit in INR"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "detect_product_category",
            "description": (
                "Convert a lead's free-text requirement into a product category (Office Furniture, IT "
                "Hardware, Networking Equipment, Printers, Packaging, or Industrial Equipment). Always "
                "use this BEFORE calling search_suppliers or search_products for a specific lead - a "
                "lead's own 'industry' field is the buyer's business sector, not what they want to buy, "
                "and will not match supplier/product categories."
            ),
            "parameters": {
                "type": "object",
                "properties": {"requirement_text": {"type": "string", "description": "The lead's requirement text"}},
                "required": ["requirement_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_leads",
            "description": (
                "Find leads matching filters (priority, location, industry, minimum score), sorted by "
                "lead score with the highest first. Use this to find leads matching a description, "
                "e.g. 'the highest-priority lead' or 'high-value leads from Mumbai'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "priority": {"type": "string", "description": "HIGH, MEDIUM, or LOW"},
                    "location": {"type": "string", "description": "City, e.g. 'Mumbai'"},
                    "industry": {"type": "string", "description": "Business sector, e.g. 'Manufacturing'"},
                    "min_score": {"type": "number", "description": "Minimum lead score, 0-10"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_lead_details",
            "description": "Get full details of one lead by its ID.",
            "parameters": {
                "type": "object",
                "properties": {"lead_id": {"type": "integer"}},
                "required": ["lead_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_supplier_details",
            "description": "Get full details of one supplier by its ID, including the products they sell.",
            "parameters": {
                "type": "object",
                "properties": {"supplier_id": {"type": "integer"}},
                "required": ["supplier_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_deal_value",
            "description": "Calculate an estimated deal value from a budget, or from a unit price and quantity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "budget": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "quantity": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_business_statistics",
            "description": (
                "Get overall lead statistics: totals by priority, average score, total deal value, "
                "top industry by lead count, top industry by potential deal value, and a full "
                "deal-value-by-industry breakdown."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_sales_guidelines",
            "description": (
                "Search our internal sales guideline/policy documents for an answer to a policy question, "
                "e.g. response time expectations, bulk order rules, or how to handle a difficult customer. "
                "Use this for 'what should I do' / 'what is the policy' style questions, not for looking up "
                "specific leads or suppliers."
            ),
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string", "description": "The policy question to look up"}},
                "required": ["question"],
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "detect_product_category": detect_product_category,
    "search_leads": search_leads,
    "search_suppliers": search_suppliers,
    "search_products": search_products,
    "get_lead_details": get_lead_details,
    "get_supplier_details": get_supplier_details,
    "calculate_deal_value": calculate_deal_value,
    "get_business_statistics": get_business_statistics,
    "search_sales_guidelines": search_sales_guidelines,
}

TOOLS_NEEDING_DB = {"search_leads", "search_suppliers", "search_products", "get_lead_details", "get_supplier_details", "get_business_statistics"}


def run_tool(name: str, arguments: dict, db: Session) -> dict:
    func_to_call = TOOL_FUNCTIONS.get(name)
    if func_to_call is None:
        return {"error": f"Unknown tool: {name}"}

    try:
        if name in TOOLS_NEEDING_DB:
            return func_to_call(db, **arguments)
        return func_to_call(**arguments)
    except TypeError as exc:
        return {"error": f"Invalid arguments for {name}: {exc}"}
