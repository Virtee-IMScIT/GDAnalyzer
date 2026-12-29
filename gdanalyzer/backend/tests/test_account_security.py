"""Password change, profile hardening, recovery-code limits and settings actually being applied."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository
from backend.services.scoring_service import ScoringService

pytestmark = pytest.mark.real_auth
PW = "Strong-pass-1"
SEG = [{"start": 0, "end": 30, "speaker": "Asha", "text": "Remote work improves productivity because people avoid commuting."}]


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    db = tmp_path / "sec.db"
    monkeypatch.setenv("GD_DB_PATH", str(db)); monkeypatch.setenv("GDA_SEED_DEMO_DATA", "false")
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    c = TestClient(app)
    tok = c.post("/api/auth/register", json={"name": "Sam", "email": "sam@example.com", "password": PW, "organization": "O", "consent_accepted": True}).json()["access_token"]
    return c, {"Authorization": f"Bearer {tok}"}


def test_change_password_requires_correct_current(ctx):
    c, h = ctx
    assert c.post("/api/auth/change-password", headers=h, json={"current_password": "wrong", "new_password": "Another-pass-2"}).status_code == 400
    assert c.post("/api/auth/change-password", headers=h, json={"current_password": PW, "new_password": "short"}).status_code == 400
    assert c.post("/api/auth/change-password", headers=h, json={"current_password": PW, "new_password": "Another-pass-2"}).status_code == 200
    assert c.post("/api/auth/login", json={"email": "sam@example.com", "password": PW}).status_code == 401
    assert c.post("/api/auth/login", json={"email": "sam@example.com", "password": "Another-pass-2"}).status_code == 200


def test_profile_update_cannot_change_password(ctx):
    c, h = ctx
    r = c.put("/api/auth/profile", headers=h, json={"name": "Sam R", "new_password": "Hijacked-pass-9"})
    assert r.status_code == 200 and r.json()["user"]["name"] == "Sam R"
    assert c.post("/api/auth/login", json={"email": "sam@example.com", "password": PW}).status_code == 200
    assert c.post("/api/auth/login", json={"email": "sam@example.com", "password": "Hijacked-pass-9"}).status_code == 401


def test_duplicate_email_is_a_clean_400(ctx):
    c, h = ctx
    c.post("/api/auth/register", json={"name": "Other", "email": "other@example.com", "password": PW, "organization": "O", "consent_accepted": True})
    assert c.put("/api/auth/profile", headers=h, json={"email": "other@example.com"}).status_code == 400


def test_recovery_code_locks_after_five_wrong_guesses(ctx):
    c, _ = ctx
    code = c.post("/api/auth/forgot-password", json={"email": "sam@example.com"}).json()["recovery_code"]
    for _ in range(5):
        assert c.post("/api/auth/reset-password", json={"email": "sam@example.com", "recovery_code": "000000", "new_password": "Brand-new-pass-3"}).status_code >= 400
    r = c.post("/api/auth/reset-password", json={"email": "sam@example.com", "recovery_code": code, "new_password": "Brand-new-pass-3"})
    assert r.status_code >= 400   # correct code is rejected once the attempt budget is spent


def test_saved_settings_are_applied_but_explicit_values_win(ctx, monkeypatch):
    c, h = ctx
    c.put("/api/settings", headers=h, json={"default_slot_seconds": 90, "relevance_threshold": 0.6, "borderline_threshold": 0.4,
                                           "score_weights": {"relevance": 0.1, "participation": 0.6, "structure": 0.2, "initiative": 0.1, "speech_quality": 0.0, "novelty": 0.0}})
    seen = {}
    real = ScoringService.run_full_evaluation
    def spy(**kw):
        seen.update(kw); return real(**kw)
    monkeypatch.setattr(ScoringService, "run_full_evaluation", staticmethod(spy))
    c.post("/api/evaluation/run", headers=h, json={"topic": "Remote work", "segments": SEG})
    assert seen["slot_seconds"] == 90 and seen["relevant_threshold"] == 0.6 and seen["weights"]["participation"] == 0.6
    seen.clear()
    c.post("/api/evaluation/run", headers=h, json={"topic": "Remote work", "segments": SEG, "slot_seconds": 150})
    assert seen["slot_seconds"] == 150            # explicit request value beats saved default
