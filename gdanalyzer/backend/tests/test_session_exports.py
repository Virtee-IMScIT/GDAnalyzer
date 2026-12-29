"""Session-based report listing and CSV/PDF/XLSX export from stored evaluation data."""
import io
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository

SEGMENTS = [
    {"start": 0, "end": 30, "speaker": "Asha", "text": "AI can automate repetitive jobs, but new roles will also emerge because technology creates demand."},
    {"start": 30, "end": 50, "speaker": "Ben", "text": "However, workers need training. For example, factories now need robot technicians."},
    {"start": 50, "end": 70, "speaker": "Chen", "text": "I agree that reskilling matters for the future of jobs."},
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / "exp.db"
    monkeypatch.setenv("GD_DB_PATH", str(db))
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    repository.create_user("Owner", "owner@example.com", "Owner-pass-123")  # becomes user id 1 (the test override user)
    return TestClient(app)


def _session(client):
    r = client.post("/api/sessions", json={"title": "Export GD", "topic": "AI and jobs", "duration_seconds": 600, "slot_seconds": 120, "expected_participants": 3})
    return r.json()["session"]["id"]


def test_unknown_session_is_404(client):
    assert client.get("/api/reports/session/99999").status_code == 404
    assert client.get("/api/reports/session/99999/xlsx").status_code == 404


def test_unevaluated_session_lists_empty_and_export_is_clear_404(client):
    sid = _session(client)
    body = client.get(f"/api/reports/session/{sid}").json()
    assert body["evaluated"] is False and body["reports"] == []
    for kind in ("csv", "pdf", "xlsx"):
        r = client.get(f"/api/reports/session/{sid}/{kind}")
        assert r.status_code == 404 and "No evaluation" in r.json()["detail"]


def test_exports_are_built_from_stored_evaluation(client):
    sid = _session(client)
    run = client.post("/api/evaluation/run", json={"session_id": sid, "topic": "AI and jobs", "segments": SEGMENTS, "slot_seconds": 120, "expected_participants": 3})
    assert run.status_code == 200, run.text

    lst = client.get(f"/api/reports/session/{sid}").json()
    assert lst["evaluated"] and {r["speaker_label"] for r in lst["reports"]} == {"Asha", "Ben", "Chen"}

    csv = client.get(f"/api/reports/session/{sid}/csv")
    assert csv.status_code == 200 and b"Asha" in csv.content and "attachment" in csv.headers["content-disposition"]

    pdf = client.get(f"/api/reports/session/{sid}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    xlsx = client.get(f"/api/reports/session/{sid}/xlsx")
    assert xlsx.status_code == 200
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(xlsx.content))
    assert "Scores" in wb.sheetnames and "Limitations" in wb.sheetnames
    flat = " ".join(str(c.value) for row in wb["Scores"].iter_rows() for c in row)
    assert "Asha" in flat and "Ben" in flat and "Chen" in flat
