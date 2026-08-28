"""
Import every model here so a single `import app.models` registers all
tables on Base.metadata - needed for create_all() and Alembic autogenerate.
"""

from app.models.document import Document
from app.models.lead import Lead, LeadPriority, LeadStatus
from app.models.lead_analysis import LeadAnalysis
from app.models.product import Product
from app.models.supplier import Supplier
from app.models.user import User

__all__ = [
    "Document",
    "Lead",
    "LeadPriority",
    "LeadStatus",
    "LeadAnalysis",
    "Product",
    "Supplier",
    "User",
]
