"""
Shared pytest fixtures.

Plain SQLAlchemy/pytest setup, no AI here. Tests run against a
SEPARATE database ("salespilot_test") on the same Postgres server used
for development, so running the test suite never touches or wipes the
demo data you're looking at in the browser. Tables are created fresh
before each test and dropped after, so every test starts from a clean,
predictable database state.
"""

import psycopg2
import pytest
from psycopg2 import sql
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.session import Base, get_db
from app.main import app

TEST_DB_NAME = "salespilot_test"


def _admin_connection_params():
    """Connect to the default 'postgres' database (not our app database)
    so we're allowed to CREATE/DROP the test database itself."""
    from urllib.parse import urlparse

    # settings.database_url looks like postgresql+psycopg2://user:pass@host:port/dbname
    parsed = urlparse(settings.database_url.replace("+psycopg2", ""))
    return {
        "host": parsed.hostname,
        "port": parsed.port,
        "user": parsed.username,
        "password": parsed.password,
    }


@pytest.fixture(scope="session", autouse=True)
def _create_test_database():
    """Runs once for the whole test session: creates salespilot_test if
    it doesn't already exist. Uses psycopg2 directly (not SQLAlchemy)
    because CREATE DATABASE can't run inside SQLAlchemy's transaction."""
    params = _admin_connection_params()
    conn = psycopg2.connect(dbname="postgres", **params)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB_NAME,))
            if cur.fetchone() is None:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DB_NAME)))
    finally:
        conn.close()


@pytest.fixture()
def db_session():
    """
    Gives each test a fresh database: creates all tables, yields a
    SQLAlchemy session to use, then drops all tables afterward. This
    means tests never depend on leftover data from a previous test run.
    """
    test_url = settings.database_url.rsplit("/", 1)[0] + f"/{TEST_DB_NAME}"
    engine = create_engine(test_url)
    Base.metadata.create_all(bind=engine)

    TestSessionLocal = sessionmaker(bind=engine)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """
    A FastAPI TestClient wired to use the test database session above
    instead of the real one - overrides the get_db dependency for the
    duration of the test only, then restores it.
    """
    from fastapi.testclient import TestClient

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
