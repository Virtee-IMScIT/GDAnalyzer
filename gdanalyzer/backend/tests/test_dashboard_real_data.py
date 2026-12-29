"""Dashboard figures must come from stored data only (no placeholder numbers)."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository


@pytest.fixture
def empty_client(tmp_path, monkeypatch):
    db = tmp_path / "empty.db"
    monkeypatch.setenv("GD_DB_PATH", str(db))
    monkeypatch.setenv("GDA_SEED_DEMO_DATA", "false")
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    repository.create_user("Owner", "owner@example.com", "Owner-pass-123")  # becomes user id 1 (the test override user)
    return TestClient(app)


def test_empty_database_has_no_fabricated_numbers(empty_client):
    data = empty_client.get("/api/dashboard/overview").json()
    k = data["kpis"]
    assert k["total_sessions"] == 0 and k["total_participants"] == 0
    assert k["average_performance_score"] is None
    assert k["completion_rate"] is None
    assert all(v is None for v in data["trends"].values())
    assert len(data["activity_chart"]) == 7
    assert all(d["sessions"] == 0 and d["participants"] == 0 and d["average_score"] is None for d in data["activity_chart"])
    assert all(b["count"] == 0 for b in data["performance_distribution"])
    assert data["insights"] == [] and data["recent_sessions"] == []


def test_created_session_shows_up_in_totals_and_todays_bucket(empty_client):
    r = empty_client.post("/api/sessions", json={"title": "Real GD", "topic": "Remote work", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 3})
    assert r.status_code in (200, 201), r.text
    data = empty_client.get("/api/dashboard/overview").json()
    assert data["kpis"]["total_sessions"] == 1
    assert data["activity_chart"][-1]["sessions"] == 1
    assert data["kpis"]["completion_rate"] == 0.0


