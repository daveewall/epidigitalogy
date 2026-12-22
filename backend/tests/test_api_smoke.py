"""
Smoke tests for the API. `make verify` runs these against a scratch Postgres
loaded with backend/migrations/*.sql and e2e/fixtures/seed.sql
(12 events: 6 Defender + 6 Bitdefender, 5 hosts, 4 default groups).
"""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "healthy"}


def test_login_admin(client):
    r = client.post("/api/auth/token", json={"username": "admin", "password": "admin"})
    assert r.status_code == 200, r.text
    assert r.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    r = client.post("/api/auth/token", json={"username": "admin", "password": "nope"})
    assert r.status_code == 401


def test_events_list(client, needs_db):
    r = client.get("/api/events/")
    assert r.status_code == 200, r.text
    events = r.json()
    assert len(events) == 12
    assert {e["source_system"] for e in events} == {"microsoft_defender", "bitdefender"}


def test_events_filter_by_source(client, needs_db):
    r = client.get("/api/events/", params={"source_system": "bitdefender"})
    assert r.status_code == 200, r.text
    assert len(r.json()) == 6


def test_event_statistics(client, needs_db):
    r = client.get("/api/events/statistics/summary")
    assert r.status_code == 200, r.text
    stats = r.json()
    assert stats["total_events"] == 12
    assert stats["by_source"] == {"microsoft_defender": 6, "bitdefender": 6}


def test_hosts_list(client, needs_db):
    r = client.get("/api/hosts/")
    assert r.status_code == 200, r.text
    assert len(r.json()) == 5


def test_groups_list(client, needs_db):
    r = client.get("/api/groups/")
    assert r.status_code == 200, r.text
    names = {g["name"] for g in r.json()}
    assert {"All Hosts", "High Priority", "Workstations", "Servers"} <= names
