"""
The demo data must reach the database, with recognisable hosts.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import generate_demo_data


@pytest.fixture
def db(client, monkeypatch):
    """Point ingestion at the same per-test database the client reads from."""
    from app.main import app
    from app.models import database as db_module

    override = app.dependency_overrides[db_module.get_db_session]
    monkeypatch.setattr(db_module, "get_db_session", lambda: next(override()))


def ingest(client, source_system, events):
    resp = client.post("/api/events/ingest", json={"source_system": source_system, "events": events})
    assert resp.status_code == 200, resp.text
    return resp.json()["saved_events"]


def test_demo_events_are_saved_and_listed(client, db):
    demo = generate_demo_data.DemoDataGenerator()
    assert ingest(client, "microsoft_defender", demo.defender_events) == 50
    assert ingest(client, "bitdefender", demo.bitdefender_events) == 30

    assert client.get("/api/events/statistics/summary").json()["total_events"] == 80
    names = {h["defender_hostname"] for h in client.get("/api/hosts/").json()}
    assert {"DESKTOP-1000", "BD-HOST-1000"} <= names
    assert len(names) == 80
    assert "{}" not in {e["threat_name"] for e in client.get("/api/events/").json()}


def test_bad_host_details_do_not_fail_the_batch(client, db):
    def event(name, ip):
        return {"message": {"event": "av", "computer_name": name, "computer_id": "SAME-ID", "computer_ip": ip}}

    assert ingest(client, "bitdefender", [event("old-name", "10.0.0.5"), event("new-name", "n/a")]) == 2

    hosts = {h["defender_hostname"]: h for h in client.get("/api/hosts/").json()}
    assert hosts["old-name"]["bitdefender_computer_id"] == "SAME-ID"
    assert hosts["old-name"]["ip_address"] == "10.0.0.5"
    assert hosts["new-name"]["bitdefender_computer_id"] is None
    assert hosts["new-name"]["ip_address"] is None


def test_generator_fails_when_backend_is_down(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_demo_data, "API_URL", "http://127.0.0.1:9")
    monkeypatch.setattr(generate_demo_data, "DEMO_DIR", tmp_path)
    assert generate_demo_data.main() == 1
