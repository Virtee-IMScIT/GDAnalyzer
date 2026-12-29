"""Test suite for GDAnalyzer FastAPI REST Endpoints."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    test_db = tmp_path / "api_test.db"
    monkeypatch.setenv("GD_DB_PATH", str(test_db))
    monkeypatch.setattr("config.DB_PATH", test_db)
    repository.init_db(str(test_db))
    repository.seed_initial_data_if_empty()

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

@pytest.mark.real_auth
def test_auth_register_and_login():
    reg_resp = client.post("/api/auth/register", json={
        "name": "Prof. Alan Turing",
        "email": "alan.turing@cambridge.edu",
        "password": "securepassword123",
        "organization": "Cambridge University",
        "consent_accepted": True
    })
    assert reg_resp.status_code == 200
    reg_data = reg_resp.json()
    assert reg_data["status"] == "success"
    assert "access_token" in reg_data
    token = reg_data["access_token"]

    # Login
    login_resp = client.post("/api/auth/login", json={
        "email": "alan.turing@cambridge.edu",
        "password": "securepassword123"
    })
    assert login_resp.status_code == 200
    assert login_resp.json()["user"]["name"] == "Prof. Alan Turing"

    # Get profile
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["user"]["email"] == "alan.turing@cambridge.edu"

def test_dashboard_overview():
    resp = client.get("/api/dashboard/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert "kpis" in data
    assert data["kpis"]["total_sessions"] >= 3
    assert len(data["activity_chart"]) == 7
    assert len(data["recent_sessions"]) > 0

def test_sessions_crud():
    create_resp = client.post("/api/sessions", json={
        "title": "Quantum Computing Impact on Cryptography",
        "topic": "Will quantum computers break RSA encryption?",
        "duration_seconds": 600,
        "slot_seconds": 120,
        "expected_participants": 4,
        "participant_names": ["Alice", "Bob", "Charlie", "Diana"]
    })
    assert create_resp.status_code == 200
    sess = create_resp.json()["session"]
    sess_id = sess["id"]
    assert sess["title"] == "Quantum Computing Impact on Cryptography"
    assert len(sess["participants"]) == 4

    # Get by id
    get_resp = client.get(f"/api/sessions/{sess_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["session"]["id"] == sess_id

    # Update
    update_resp = client.put(f"/api/sessions/{sess_id}", json={
        "status": "active",
        "description": "Updated assessment description."
    })
    assert update_resp.status_code == 200
    assert update_resp.json()["session"]["status"] == "active"

def test_participants_crud():
    create_resp = client.post("/api/participants", json={
        "name": "Kavita Krishnan",
        "email": "kavita.k@tech.edu",
        "student_id": "CS-9901",
        "department": "Computer Science"
    })
    assert create_resp.status_code == 200
    p = create_resp.json()["participant"]
    pid = p["id"]

    list_resp = client.get("/api/participants")
    assert list_resp.status_code == 200
    assert any(x["id"] == pid for x in list_resp.json()["participants"])

def test_evaluation_pipeline_and_reports():
    sample_resp = client.get("/api/evaluation/sample-transcript")
    assert sample_resp.status_code == 200
    sample_data = sample_resp.json()
    segments = sample_data["segments"]
    topic = sample_data["topic"]

    # Run full evaluation
    eval_resp = client.post("/api/evaluation/run", json={
        "topic": topic,
        "segments": segments,
        "slot_seconds": 120,
        "expected_participants": 3
    })
    assert eval_resp.status_code == 200
    res_data = eval_resp.json()
    assert "result" in res_data
    assert "scores" in res_data["result"]
    assert "Asha" in res_data["result"]["scores"]

    # Check reports list
    reports_resp = client.get("/api/reports")
    assert reports_resp.status_code == 200
    reports = reports_resp.json()["reports"]
    assert len(reports) >= 3

    # Check compare endpoint
    session_id = res_data["session_id"]
    comp_resp = client.get(f"/api/reports/compare?session_id={session_id}")
    assert comp_resp.status_code == 200
    assert len(comp_resp.json()["comparison"]) == 3

    # Check export CSV and PDF
    rep_id = reports[0]["id"]
    csv_resp = client.get(f"/api/reports/{rep_id}/export/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert len(csv_resp.content) > 100

    pdf_resp = client.get(f"/api/reports/{rep_id}/export/pdf")
    assert pdf_resp.status_code == 200
    assert "application/pdf" in pdf_resp.headers["content-type"]
    assert pdf_resp.content.startswith(b"%PDF")

def test_history_and_settings():
    hist_resp = client.get("/api/history")
    assert hist_resp.status_code == 200

    settings_resp = client.get("/api/settings")
    assert settings_resp.status_code == 200
    assert settings_resp.json()["settings"]["default_slot_seconds"] == 120

    put_settings = client.put("/api/settings", json={
        "default_slot_seconds": 150,
        "dark_mode": True
    })
    assert put_settings.status_code == 200
    assert put_settings.json()["settings"]["default_slot_seconds"] == 150
