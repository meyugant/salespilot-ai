"""
PostgreSQL connection setup.

Normal Python / SQLAlchemy code, no AI here. This file creates the
"engine" (the object that knows how to talk to Postgres) and a
SessionLocal factory (creates one database conversation per request).

Why SQLAlchemy: it lets us write Python classes (models) instead of
raw SQL for everyday CRUD, while still allowing raw SQL/parameterized
queries where we need them (see the BI tool in a later phase).
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# The engine manages a pool of real connections to Postgres.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# Each request gets its own Session from this factory.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class every SQLAlchemy model (Lead, Supplier, ...) inherits from."""

    pass


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency. Opens one DB session per request and always
    closes it afterwards, even if the request raised an error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
