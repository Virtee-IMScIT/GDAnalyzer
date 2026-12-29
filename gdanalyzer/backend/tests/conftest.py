import sys
from pathlib import Path

import pytest

# Tests for the retired Streamlit prototype UI (module `app`). They cannot import without `streamlit`
# and no longer apply to the React + FastAPI app, so they are skipped rather than deleted.
collect_ignore = ["test_app_smoke.py", "test_app_workflow.py", "test_final_alignment.py",
                  "test_new_reports_app.py", "test_v4_final.py", "test_v5_demos.py", "test_v6_final.py"]

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.relevance import BagOfWordsEmbedder  # noqa: E402


@pytest.fixture
def embedder():
    """Keyword-overlap embedder: lets tests run fast and offline (no model download)."""
    return BagOfWordsEmbedder()


@pytest.fixture
def segments():
    def seg(start, end, speaker, text):
        return {"start": start, "end": end, "speaker": speaker, "text": text}
    return [
        seg(0, 10, "Asha", "AI can automate repetitive jobs, but new jobs may also emerge because of technology."),
        seg(10, 14, "Ben", "My favourite sport is cricket and I play every weekend."),
        seg(14, 30, "Asha", "For example, factories use robots, however humans still design and repair them."),
        seg(30, 36, "Ben", "AI will change many jobs in the future."),
        seg(36, 40, "Chen", "Jobs will change."),
    ]


def make_segments(*rows):
    """rows: (start, end, speaker, text)"""
    return [{"start": a, "end": b, "speaker": c, "text": d} for a, b, c, d in rows]


@pytest.fixture(autouse=True)
def isolated_history_db(tmp_path, monkeypatch):
    """Never touch the real data/history.db during tests."""
    import config
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test_history.db")


@pytest.fixture(autouse=True)
def _demo_seed_and_auth(request, monkeypatch):
    """Legacy API tests predate auth enforcement and rely on demo data.

    - Enables opt-in demo seeding.
    - Overrides require_user with a fixed user, UNLESS the test is marked `real_auth`.
    """
    monkeypatch.setenv("GDA_SEED_DEMO_DATA", "true")
    try:
        from backend.main import app
        from backend.api.auth import require_user
    except Exception:  # module-only tests don't need the app
        yield
        return
    if request.node.get_closest_marker("real_auth"):
        app.dependency_overrides.pop(require_user, None)
    else:
        app.dependency_overrides[require_user] = lambda: {"id": 1, "email": "test@example.com", "name": "Test User"}
    yield
    app.dependency_overrides.pop(require_user, None)
