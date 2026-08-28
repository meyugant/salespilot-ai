"""Supplier read API. Suppliers are demo/seed data (see app/services/seed.py)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.supplier import Supplier
from app.schemas.supplier import SupplierListResponse, SupplierOut

router = APIRouter(prefix="/api/suppliers", tags=["suppliers"])


@router.get("", response_model=SupplierListResponse)
def list_suppliers(
    db: Session = Depends(get_db),
    industry: str | None = None,
    location: str | None = None,
) -> dict:
    query = db.query(Supplier)
    if industry:
        query = query.filter(Supplier.industry == industry)
    if location:
        query = query.filter(Supplier.location == location)

    total = query.with_entities(func.count(Supplier.id)).scalar()
    items = query.order_by(Supplier.rating.desc()).all()
    return {"items": items, "total": total}


@router.get("/{supplier_id}", response_model=SupplierOut)
def get_supplier(supplier_id: int, db: Session = Depends(get_db)) -> Supplier:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail=f"Supplier {supplier_id} not found")
    return supplier
