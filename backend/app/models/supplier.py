"""
Supplier model. All supplier data in this project is fictional demo data
(see app/services/seed.py) used to make supplier search and recommendation
features work against a real database instead of hardcoded lists.
"""

from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    name: Mapped[str] = mapped_column(String(200))
    industry: Mapped[str] = mapped_column(String(100), index=True)
    location: Mapped[str] = mapped_column(String(100), index=True)

    rating: Mapped[float] = mapped_column(Float)  # 0-5 stars, demo data
    minimum_order_quantity: Mapped[int] = mapped_column(Integer)
    average_delivery_days: Mapped[int] = mapped_column(Integer)
    bulk_discount_percent: Mapped[float] = mapped_column(Float, default=0)

    products = relationship("Product", back_populates="supplier", cascade="all, delete-orphan")
