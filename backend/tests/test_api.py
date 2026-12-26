"""
API tests for write endpoints: the UUID binding fix must make all DB writes
succeed on SQLite. If any of these fail, the fix regressed.
"""
import uuid
from datetime import datetime


class TestWriteEndpoints:
    """Every endpoint that inserts a row must return 2xx on SQLite."""

    def test_create_host(self, client):
        resp = client.post("/api/hosts/", json={
            "defender_hostname": "test-host-01",
            "fqdn": "test01.example.com",
            "ip_address": "10.0.0.50",
            "agent_status": "active",
        })
        assert resp.status_code == 200, f"POST /api/hosts/ -> {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["id"]
        # id must be a valid UUID string (the fix produces str(uuid4))
        uuid.UUID(body["id"])  # raises if not a UUID
        assert body["defender_hostname"] == "test-host-01"

    def test_create_event(self, client):
        # Create a host first (dependency for event)
        host_resp = client.post("/api/hosts/", json={"defender_hostname": "h1"})
        assert host_resp.status_code == 200
        host_id = host_resp.json()["id"]

        resp = client.post("/api/events/", json={
            "host_id": host_id,
            "timestamp": "2026-12-22T12:00:00",
            "source_system": "microsoft_defender",
            "event_type": "malware_detection",
            "severity": "high",
            "threat_name": "TestWare",
        })
        assert resp.status_code == 200, f"POST /api/events/ -> {resp.status_code}: {resp.text}"
        body = resp.json()
        uuid.UUID(body["id"])
        assert body["host_id"] == host_id

    def test_create_group(self, client):
        resp = client.post("/api/groups/", json={
            "name": "critical-workstations",
            "description": "High-value endpoints",
            "group_type": "asset_group",
        })
        assert resp.status_code == 200, f"POST /api/groups/ -> {resp.status_code}: {resp.text}"
        body = resp.json()
        uuid.UUID(body["id"])
        assert body["name"] == "critical-workstations"

    def test_ingest_events(self, client):
        # First create a host so ingest has something to attach to
        host_resp = client.post("/api/hosts/", json={"defender_hostname": "ingest-host"})
        assert host_resp.status_code == 200

        resp = client.post("/api/events/ingest", json={
            "source_system": "microsoft_defender",
            "events": [
                {"EventData": {"Data": {"Threat Name": "Trojan.Test", "Path": "C:\\temp\\x.exe"}}},
            ],
        })
        assert resp.status_code == 200, f"POST /api/events/ingest -> {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["processed_events"] >= 1
        assert body["saved_events"] >= 1

    def test_add_host_to_group(self, client):
        host_resp = client.post("/api/hosts/", json={"defender_hostname": "grouped-host"})
        group_resp = client.post("/api/groups/", json={"name": "g1"})
        assert host_resp.status_code == 200
        assert group_resp.status_code == 200
        host_id = host_resp.json()["id"]
        group_id = group_resp.json()["id"]

        resp = client.post(f"/api/groups/{group_id}/hosts/{host_id}")
        assert resp.status_code == 200, f"membership -> {resp.status_code}: {resp.text}"

        # Duplicate membership should be 400, not 500
        resp2 = client.post(f"/api/groups/{group_id}/hosts/{host_id}")
        assert resp2.status_code == 400, f"duplicate membership -> {resp2.status_code}: {resp2.text}"

        # Removing a non-member should be 404
        resp3 = client.delete(f"/api/groups/{group_id}/hosts/{uuid.uuid4()}")
        assert resp3.status_code == 404

    def test_write_then_read_back(self, client):
        """The full round trip: write a host, then read it via list and get."""
        created = client.post("/api/hosts/", json={"defender_hostname": "roundtrip-host"})
        assert created.status_code == 200
        host_id = created.json()["id"]

        got = client.get(f"/api/hosts/{host_id}")
        assert got.status_code == 200
        assert got.json()["id"] == host_id

        listed = client.get("/api/hosts/")
        assert listed.status_code == 200
        assert any(h["id"] == host_id for h in listed.json())

    def test_delete_group(self, client):
        """DELETE /api/groups/{id} removes the group and cleans up memberships."""
        # Create a group and add a host to it
        group_resp = client.post("/api/groups/", json={"name": "to-delete"})
        assert group_resp.status_code == 200
        group_id = group_resp.json()["id"]

        host_resp = client.post("/api/hosts/", json={"defender_hostname": "del-host"})
        assert host_resp.status_code == 200
        host_id = host_resp.json()["id"]

        # Add host to group
        add_resp = client.post(f"/api/groups/{group_id}/hosts/{host_id}")
        assert add_resp.status_code == 200

        # Delete the group
        del_resp = client.delete(f"/api/groups/{group_id}")
        assert del_resp.status_code == 200, f"DELETE /api/groups/{group_id} -> {del_resp.status_code}: {del_resp.text}"
        assert "deleted" in del_resp.json()["message"].lower()

        # Group should be gone
        get_resp = client.get(f"/api/groups/{group_id}")
        assert get_resp.status_code == 404

        listed = client.get("/api/groups/")
        assert listed.status_code == 200
        assert not any(g["id"] == group_id for g in listed.json())

        # Memberships should be cleaned up
        hosts_resp = client.get(f"/api/groups/{group_id}/hosts")
        assert hosts_resp.status_code == 404

    def test_delete_nonexistent_group_404(self, client):
        """DELETE on a non-existent group returns 404."""
        resp = client.delete(f"/api/groups/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_statistics_after_writes(self, client):
        host_resp = client.post("/api/hosts/", json={"defender_hostname": "stats-host"})
        assert host_resp.status_code == 200
        host_id = host_resp.json()["id"]

        for sev in ("low", "high", "critical"):
            r = client.post("/api/events/", json={
                "host_id": host_id,
                "timestamp": "2026-12-22T12:00:00",
                "source_system": "microsoft_defender",
                "event_type": "malware_detection",
                "severity": sev,
            })
            assert r.status_code == 200

        stats = client.get("/api/events/statistics/summary")
        assert stats.status_code == 200
        body = stats.json()
        assert body["total_events"] == 3
        assert body["by_severity"].get("high") == 1


class TestReadEndpoints:
    """Read paths must stay healthy (regression guard)."""

    def test_health(self, client):
        assert client.get("/health").status_code == 200

    def test_login_bad_password(self, client):
        # The in-memory users_db auto-creates 'admin' on first login with the
        # correct password; a wrong password for an unknown user 401s.
        resp = client.post("/api/auth/token", json={"username": "admin", "password": "***"})
        assert resp.status_code == 401

    def test_login_unknown_user_wrong_password(self, client):
        resp = client.post("/api/auth/token", json={"username": "nobody", "password": "***"})
        assert resp.status_code == 401

    def test_list_empty(self, client):
        for path in ("/api/events/", "/api/hosts/", "/api/groups/"):
            resp = client.get(path)
            assert resp.status_code == 200, f"GET {path} -> {resp.status_code}"
            assert resp.json() == []

    def test_get_missing_host_404(self, client):
        resp = client.get(f"/api/hosts/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestHostIdDerivation:
    """plugins/manager.derive_host_id must be deterministic across sources."""

    def test_same_hostname_same_id(self):
        from app.plugins.manager import derive_host_id
        a = derive_host_id({"hostname": "ws-001"})
        b = derive_host_id({"hostname": "ws-001"})
        assert a == b
        uuid.UUID(a)  # must be a valid UUID string

    def test_different_hosts_different_ids(self):
        from app.plugins.manager import derive_host_id
        a = derive_host_id({"hostname": "ws-001"})
        b = derive_host_id({"hostname": "ws-002"})
        assert a != b

    def test_fallback_when_no_identity(self):
        from app.plugins.manager import derive_host_id
        a = derive_host_id({})
        assert a  # must not raise / must return something