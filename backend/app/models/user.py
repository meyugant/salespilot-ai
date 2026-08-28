"""
User model.

Minimal, per project scope (auth is optional / low priority - see
Phase 27 of the plan). Just enough to show a "logged in as" user in
the UI header without building a real auth system.
"""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(200), unique=True)
    role: Mapped[str] = mapped_column(String(50), default="sales_rep")
