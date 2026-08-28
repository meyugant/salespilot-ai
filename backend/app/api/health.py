"""
Health-check endpoint.

Plain FastAPI, no AI. This route confirms two things:
1. the API process is up
2. the API can actually reach PostgreSQL (not just that the process started)

Useful for Docker healthchecks and for quickly sanity-checking the setup.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "ok",
        "service": "SalesPilot AI backend",
        "database": db_status,
    }
