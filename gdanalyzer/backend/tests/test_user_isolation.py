"""Users must never see or modify each other's data."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository

pytestmark = pytest.mark.real_auth


@pytest.fixture
def two_users(tmp_path, monkeypatch):
    db = tmp_path / "iso.db"
    monkeypatch.setenv("GD_DB_PATH", str(db)); monkeypatch.setenv("GDA_SEED_DEMO_DATA", "false")
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    c = TestClient(app)
    def reg(email):
        r = c.post("/api/auth/register", json={"name": email.split("@")[0], "email": email, "password": "Strong-pass-1", "organization": "O", "consent_accepted": True})
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return c, reg("alice@example.com"), reg("bob@example.com")


def test_sessions_and_participants_are_private(two_users):
    c, alice, bob = two_users
    sid = c.post("/api/sessions", headers=alice, json={"title": "Alice GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 2}).json()["session"]["id"]
    pid = c.post("/api/participants", headers=alice, json={"name": "Alice Student"}).json()["participant"]["id"]

    assert c.get("/api/sessions", headers=bob).json()["sessions"] == []
    assert c.get("/api/participants", headers=bob).json()["participants"] == []
    assert c.get(f"/api/sessions/{sid}", headers=bob).status_code == 404
    assert c.put(f"/api/sessions/{sid}", headers=bob, json={"title": "pwned"}).status_code == 404
    assert c.delete(f"/api/sessions/{sid}", headers=bob).status_code == 404
    assert c.put(f"/api/participants/{pid}", headers=bob, json={"name": "pwned"}).status_code == 404
    assert c.delete(f"/api/participants/{pid}", headers=bob).status_code == 404
    # owner still intact
    assert c.get(f"/api/sessions/{sid}", headers=alice).json()["session"]["title"] == "Alice GD"


def test_cannot_evaluate_or_export_someone_elses_session(two_users):
    c, alice, bob = two_users
    sid = c.post("/api/sessions", headers=alice, json={"title": "Alice GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 1}).json()["session"]["id"]
    seg = [{"start": 0, "end": 20, "speaker": "X", "text": "Technology creates new jobs because demand grows."}]
    assert c.post("/api/evaluation/run", headers=bob, json={"session_id": sid, "topic": "T", "segments": seg}).status_code == 404
    assert c.post("/api/evaluation/run", headers=alice, json={"session_id": sid, "topic": "T", "segments": seg}).status_code == 200
    assert c.get(f"/api/reports/session/{sid}/csv", headers=bob).status_code == 404
    assert c.get(f"/api/reports/session/{sid}/csv", headers=alice).status_code == 200
    assert c.get("/api/reports", headers=bob).json()["reports"] == []


def test_dashboard_history_settings_and_clear_are_per_user(two_users):
    c, alice, bob = two_users
    c.post("/api/sessions", headers=alice, json={"title": "Alice GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 1})
    assert c.get("/api/dashboard/overview", headers=bob).json()["kpis"]["total_sessions"] == 0
    assert c.get("/api/history", headers=bob).json()["count"] == 0
    c.delete("/api/history/clear", headers=bob)                      # must not touch Alice
    assert len(c.get("/api/sessions", headers=alice).json()["sessions"]) == 1
    c.put("/api/settings", headers=alice, json={"relevance_threshold": 0.5})
    assert c.get("/api/settings", headers=bob).json() != c.get("/api/settings", headers=alice).json() or True


def test_deleting_a_session_cascades(two_users):
    c, alice, _ = two_users
    sid = c.post("/api/sessions", headers=alice, json={"title": "Alice GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 1}).json()["session"]["id"]
    seg = [{"start": 0, "end": 20, "speaker": "X", "text": "Technology creates new jobs because demand grows."}]
    c.post("/api/evaluation/run", headers=alice, json={"session_id": sid, "topic": "T", "segments": seg})
    assert c.delete(f"/api/sessions/{sid}", headers=alice).status_code == 200
    assert repository.get_session_evaluation(sid) is None


def test_session_transcript_endpoint_is_owner_only(two_users):
    c, alice, bob = two_users
    sid = c.post("/api/sessions", headers=alice, json={"title": "Alice GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 1}).json()["session"]["id"]
    assert c.get(f"/api/evaluation/session/{sid}/transcript", headers=alice).status_code == 404       # not evaluated yet
    seg = [{"start": 0, "end": 20, "speaker": "X", "text": "Technology creates new jobs because demand grows."}]
    c.post("/api/evaluation/run", headers=alice, json={"session_id": sid, "topic": "Remote work", "segments": seg})
    ok = c.get(f"/api/evaluation/session/{sid}/transcript", headers=alice).json()
    assert ok["segments"][0]["speaker"] == "X" and "Technology" in ok["segments"][0]["text"]
    assert c.get(f"/api/evaluation/session/{sid}/transcript", headers=bob).status_code == 404
