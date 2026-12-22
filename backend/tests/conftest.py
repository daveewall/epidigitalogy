import os
import sys

import pytest

# Make `app` importable when pytest runs from backend/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from app.main import app

    return TestClient(app)


@pytest.fixture(scope="session")
def needs_db():
    """API tests that read data need the seeded database `make verify` creates."""
    if not os.environ.get("DATABASE_URL"):
        pytest.skip("DATABASE_URL not set (run through `make verify`)")
