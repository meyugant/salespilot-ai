"""
Tests for the tool functions in app/ai/tools.py.

These are plain Python functions - a database query or arithmetic -
so they can be tested directly without touching the LLM at all. This
is exactly the point of keeping "tools" as separate functions instead
of inline LLM logic: they're independently testable.
"""

from app.ai.tools import calculate_deal_value, search_products, search_suppliers
from app.models.product import Product
from app.models.supplier import Supplier


def _make_supplier(db_session, **overrides):
    defaults = dict(
        name="Test Supplier",
        industry="Office Furniture",
        location="Mumbai",
        rating=4.5,
        minimum_order_quantity=10,
        average_delivery_days=7,
        bulk_discount_percent=5,
    )
    defaults.update(overrides)
    supplier = Supplier(**defaults)
    db_session.add(supplier)
    db_session.commit()
    return supplier


def test_search_suppliers_filters_by_location(db_session):
    _make_supplier(db_session, name="Mumbai Supplier", location="Mumbai")
    _make_supplier(db_session, name="Delhi Supplier", location="Delhi")

    result = search_suppliers(db_session, location="Mumbai")

    assert result["count"] == 1
    assert result["suppliers"][0]["name"] == "Mumbai Supplier"


def test_search_suppliers_filters_by_industry(db_session):
    _make_supplier(db_session, name="Furniture Supplier", industry="Office Furniture")
    _make_supplier(db_session, name="Printer Supplier", industry="Printers")

    result = search_suppliers(db_session, industry="Printers")

    assert result["count"] == 1
    assert result["suppliers"][0]["name"] == "Printer Supplier"


def test_search_suppliers_returns_empty_when_no_match(db_session):
    _make_supplier(db_session, location="Mumbai")

    result = search_suppliers(db_session, location="Nonexistent City")

    assert result["count"] == 0
    assert result["suppliers"] == []


def test_search_products_filters_by_max_price(db_session):
    supplier = _make_supplier(db_session)
    db_session.add(Product(name="Cheap Chair", category="Office Furniture", price=1000, supplier_id=supplier.id, minimum_order_quantity=1))
    db_session.add(Product(name="Expensive Chair", category="Office Furniture", price=50000, supplier_id=supplier.id, minimum_order_quantity=1))
    db_session.commit()

    result = search_products(db_session, max_price=5000)

    assert result["count"] == 1
    assert result["products"][0]["name"] == "Cheap Chair"


def test_search_products_only_returns_available_items(db_session):
    supplier = _make_supplier(db_session)
    db_session.add(Product(name="Available Item", category="Office Furniture", price=100, supplier_id=supplier.id, availability=True))
    db_session.add(Product(name="Unavailable Item", category="Office Furniture", price=100, supplier_id=supplier.id, availability=False))
    db_session.commit()

    result = search_products(db_session)

    names = [p["name"] for p in result["products"]]
    assert "Available Item" in names
    assert "Unavailable Item" not in names


def test_calculate_deal_value_uses_budget_directly():
    result = calculate_deal_value(budget=700000)
    assert result["estimated_deal_value"] == 700000
    assert "budget" in result["method"]


def test_calculate_deal_value_multiplies_unit_price_by_quantity():
    result = calculate_deal_value(unit_price=1200, quantity=500)
    assert result["estimated_deal_value"] == 600000


def test_calculate_deal_value_returns_error_when_no_inputs_given():
    result = calculate_deal_value()
    assert "error" in result
