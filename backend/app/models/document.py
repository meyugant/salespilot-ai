"""
Document model.

Metadata for the RAG source files (added in Phase 11). The actual
text lives on disk in data/documents/ and gets chunked + embedded into
a vector store; this table just tracks which files exist and lets the
UI reference them (e.g. "answer based on: lead_scoring_guidelines.txt").
"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(200), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
