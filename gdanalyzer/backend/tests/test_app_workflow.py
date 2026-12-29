"""Streamlit AppTest coverage of the user-facing workflow (fake Whisper, keyword embedder, temp history DB)."""
import glob
import tempfile
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import config
from modules import feedback
from modules import transcription as tr

ROOT = Path(__file__).resolve().parents[1]


def new_app():
    st.cache_resource.clear()
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()


def go(at, page):
    at.sidebar.radio[0].set_value(page).run()
    return at


def button(at, prefix):
    return [b for b in at.button if b.label.startswith(prefix)][0]


def box(at, prefix):
    return [c for c in at.checkbox if c.label.startswith(prefix)][0]


def texts(at):
    out = []
    for kind in ("markdown", "caption", "info", "warning", "error", "success", "subheader", "header"):
        out += [e.value for e in at.get(kind)]
    return " ".join(out)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "history.db")


class FakeModel:
    def __init__(self, behaviour):
        self.behaviour = behaviour

    def transcribe(self, path, **kw):
        class Seg:
            def __init__(self, s, e, t):
                self.start, self.end, self.text = s, e, t

        class Info:
            duration = 20

        if self.behaviour == "corrupt":
            raise RuntimeError("Invalid data found when processing input")
        if self.behaviour == "silent":
            return iter([]), Info()
        return iter([Seg(0, 8, " AI will change many jobs because of automation. "),
                     Seg(8, 20, " However new jobs such as data roles will appear. ")]), Info()


def upload_flow(monkeypatch, behaviour, name="talk.wav", data=b"RIFFfake"):
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel(behaviour))
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value((name, data, "audio/wav")).run() if at.file_uploader else None
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    return at


# ------------------------------------------------------------------ Home
def test_home_has_title_explanation_and_privacy():
    at = new_app()
    assert not at.exception
    t = texts(at)
    assert "Group Discussion Evaluation" in t and "How it works" in t
    assert "consent" in t.lower() and "best-effort" in t.lower()
    assert "not guaranteed" in t.lower() or "best-effort" in t.lower()


# --------------------------------------------------------- consent gating
def test_consent_required_for_transcribe_and_load():
    at = go(new_app(), "Analyze Discussion")
    assert button(at, "Transcribe").disabled
    [r for r in at.radio if r.label == "Input"][0].set_value("Paste labelled transcript").run()
    at.text_area[0].set_value("Asha: AI will change jobs").run()
    assert button(at, "Load transcript").disabled
    box(at, "I confirm").set_value(True).run()
    assert not button(at, "Load transcript").disabled


# ---------------------------------------------------------- audio upload
def test_audio_upload_success_shows_steps_and_cleans_temp_files(monkeypatch):
    before = set(glob.glob(str(Path(tempfile.gettempdir()) / "gd_upload_*")))
    at = upload_flow(monkeypatch, "ok")
    assert not at.exception and not at.error
    t = texts(at)
    assert "Step 1" in t and "Step 2" in t and "Step 3" in t
    assert feedback and "does not know participant identities" in t
    assert set(glob.glob(str(Path(tempfile.gettempdir()) / "gd_upload_*"))) == before   # temp audio deleted
    # transcript went through unlabelled: segments carry the unlabelled bucket, not invented names
    assert all(s["speaker"] == config.UNKNOWN_SPEAKER for s in at.session_state["segments"])


def test_empty_file_is_rejected_politely(monkeypatch):
    at = upload_flow(monkeypatch, "ok", data=b"")
    assert not at.exception
    assert any("empty" in e.value.lower() for e in at.error)


def test_corrupted_audio_shows_friendly_error_without_traceback(monkeypatch):
    at = upload_flow(monkeypatch, "corrupt")
    assert not at.exception
    msg = " ".join(e.value for e in at.error)
    assert "could not transcribe" in msg.lower() and "Traceback" not in msg


def test_silent_audio_message(monkeypatch):
    at = upload_flow(monkeypatch, "silent")
    assert any("no speech" in e.value.lower() for e in at.error)


def test_model_loading_failure_is_friendly(monkeypatch):
    def boom(size=None):
        raise tr.TranscriptionError("The speech model 'base' could not be loaded. Check your internet.")
    monkeypatch.setattr(tr, "load_model", boom)
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("a.wav", b"RIFFfake", "audio/wav")).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    assert not at.exception and any("could not be loaded" in e.value for e in at.error)


def test_temp_file_deletion_failure_is_reported(monkeypatch):
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel("ok"))
    monkeypatch.setattr(tr, "delete_quietly", lambda path: False)
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("a.wav", b"RIFFfake", "audio/wav")).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    assert any("could not be deleted" in w.value for w in at.warning)
    for p in glob.glob(str(Path(tempfile.gettempdir()) / "gd_upload_*")):   # clean up what we forced to stay
        Path(p).unlink()


# --------------------------------------------------------- relevance controls
def test_invalid_thresholds_show_friendly_error():
    at = go(new_app(), "Analyze Discussion")
    sliders = {s.label: s for s in at.sidebar.slider}
    sliders["Relevant if similarity ≥"].set_value(0.2).run()
    sliders["Borderline if similarity ≥"].set_value(0.6).run()
    assert any("Invalid thresholds" in e.value for e in at.sidebar.error)
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    assert not at.exception and any("thresholds" in e.value.lower() for e in at.error)


def test_threshold_changes_affect_labels():
    def labels(rel):
        at = go(new_app(), "Analyze Discussion")
        button(at, "Load demo transcript").click().run()
        box(at, "Use keyword").set_value(True).run()
        {s.label: s for s in at.sidebar.slider}["Relevant if similarity ≥"].set_value(rel).run()
        {s.label: s for s in at.sidebar.slider}["Borderline if similarity ≥"].set_value(0.0).run()
        button(at, "Run analysis").click().run()
        return [r["label"] for r in at.session_state["result"]["relevance_rows"]]
    assert labels(0.05).count("Relevant") > labels(0.95).count("Relevant")


# ------------------------------------------------- full demo + report page
def run_demo(at, save=False):
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    if save:
        box(at, "Save results").set_value(True).run()
    button(at, "Run analysis").click().run()
    return at


def test_report_page_elements():
    at = go(new_app(), "Analyze Discussion")
    run_demo(at)
    assert not at.exception and not at.error
    go(at, "Participant Report")
    assert not at.exception
    assert {m.label for m in at.metric} >= {"Asha", "Ben", "Chen"}
    assert len(at.get("plotly_chart")) >= 4                       # score, share, turns, relevance charts
    assert len(at.get("download_button")) == 2
    t = texts(at)
    for needle in ("DEMO DATA", "Strengths and practice suggestions", "Participation table", "Transcript",
                   "Possible repeated points", feedback.REPETITION_NOTE):
        assert needle in t, needle
    assert any("Evidence:" in c.value for c in at.caption)
    notes = " ".join(m.value for m in at.markdown)
    assert feedback.STRUCTURE_NOTE in notes and feedback.INITIATIVE_NOTE in notes   # inside the explainer expander


def test_demo_flow_marks_result_as_demo():
    at = go(new_app(), "Analyze Discussion")
    run_demo(at)
    assert at.session_state["result"]["meta"]["demo"] is True


# ------------------------------------------------------------- history
def test_history_empty_then_save_view_progress_delete():
    at = go(new_app(), "Session History")
    assert not at.exception and any("No saved sessions" in i.value for i in at.info)

    for _ in range(2):                                              # two saved sessions -> progress chart
        at = go(at, "Analyze Discussion")
        run_demo(at, save=True)
    go(at, "Session History")
    assert not at.exception
    assert len(at.dataframe) >= 2                    # summary + session results
    t = texts(at)
    assert "Practice progress indicator" in t and "not scientifically validated" in t
    assert len(at.get("plotly_chart")) == 1

    button(at, "Delete all history").click().run()
    assert not at.exception and any("No saved sessions" in i.value for i in at.info)


def test_history_database_error_is_friendly(monkeypatch, tmp_path):
    bad = tmp_path / "dir.db"
    bad.mkdir()
    monkeypatch.setattr(config, "DB_PATH", bad)
    at = go(new_app(), "Session History")
    assert not at.exception and at.error


# --------------------------------------------------------------- about
def test_about_page_is_honest_and_shows_evaluation_status():
    at = go(new_app(), "About the Project")
    assert not at.exception
    t = texts(at)
    for needle in ("not a trained model", "pretrained", "Not yet evaluated", feedback.STRUCTURE_NOTE,
                   feedback.INITIATIVE_NOTE, "Limitations"):
        assert needle in t, needle
