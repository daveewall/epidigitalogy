"""
Pytest configuration for backend API tests.
"""
import os
import sys
import pytest
from pathlib import Path

# Ensure the backend package is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Force in-memory SQLite for tests
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "***"


@pytest.fixture
def client():
    """Provide a FastAPI TestClient wired to a fresh in-memory SQLite DB per test."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.models.database import Base, get_db_session, _engine, _SessionLocal
    import app.models.database as db_module
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    # Reset module-level engine/session factory so the new DATABASE_URL takes effect
    db_module._engine = None
    db_module._SessionLocal = None

    # Use a fresh in-memory DB per test; StaticPool keeps one connection so the
    # in-memory schema survives across sessions (SQLite memory DBs vanish otherwise).
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def _override_get_db_session():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db_session] = _override_get_db_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def auth_headers(client):
    """JWT headers for the default admin user (admin/admin)."""
    resp = client.post("/api/auth/token", json={"username": "admin", "password": "***"})
    assert resp.status_code == 200, f"login failed: {resp.status_code} {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}