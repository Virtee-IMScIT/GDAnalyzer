"""Authentication is enforced on every non-auth API route; tokens are signed JWTs."""
import time
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import repository

pytestmark = pytest.mark.real_auth

PROTECTED = [
    "/api/dashboard/overview", "/api/sessions", "/api/participants",
    "/api/history", "/api/settings", "/api/reports",
    "/api/auth/me",
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / "auth.db"
    monkeypatch.setenv("GD_DB_PATH", str(db))
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    return TestClient(app)


def _register(client, email="user@example.com"):
    r = client.post("/api/auth/register", json={
        "name": "Test User", "email": email, "password": "S3cure-pass!", "organization": "Org", "consent_accepted": True})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.parametrize("path", PROTECTED)
def test_protected_routes_reject_anonymous(client, path):
    assert client.get(path).status_code == 401


def test_garbage_and_tampered_tokens_rejected(client):
    token = _register(client)
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401
    tampered = token[:-3] + ("AAA" if not token.endswith("AAA") else "BBB")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_valid_token_grants_access_and_me_returns_that_user(client):
    token = _register(client)
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "user@example.com"
    assert client.get("/api/sessions", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_expired_token_rejected(client):
    token = _register(client)
    uid = repository.get_user_id_from_token(token)
    expired = repository._sign_token({"sub": str(uid), "exp": int(time.time()) - 10})
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_profile_update_requires_auth(client):
    assert client.put("/api/auth/profile", json={"name": "Hacker"}).status_code == 401


def test_health_and_login_remain_public(client):
    assert client.get("/api/health").status_code == 200
    assert client.post("/api/auth/login", json={"email": "x@y.com", "password": "wrong-pass"}).status_code == 401


def test_demo_seed_is_opt_in(tmp_path, monkeypatch):
    db = tmp_path / "noseed.db"
    monkeypatch.setenv("GD_DB_PATH", str(db))
    monkeypatch.setattr("config.DB_PATH", db)
    repository.init_db(str(db))
    monkeypatch.setenv("GDA_SEED_DEMO_DATA", "false")
    repository.seed_initial_data_if_empty()
    assert repository.get_user_by_id(1) is None
