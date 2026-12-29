"""Runs the real Streamlit app headlessly with a pasted transcript and the keyword test embedder."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_full_flow_without_models():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    for page in ["Analyze Discussion", "Participant Report", "Session History", "About the Project"]:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception
    at.sidebar.radio[0].set_value("Analyze Discussion").run()
    at.text_input[0].set_value("Will AI replace human jobs?")
    [r for r in at.radio if r.label == "Input"][0].set_value("Paste labelled transcript").run()
    box = lambda p: [c for c in at.checkbox if c.label.startswith(p)][0]
    box("I confirm").set_value(True)
    box("Use keyword").set_value(True)
    at.text_area[0].set_value((ROOT / "data" / "sample_transcript.txt").read_text()).run()
    [b for b in at.button if b.label == "Load transcript"][0].click().run()
    [b for b in at.button if b.label == "Run analysis"][0].click().run()
    assert not at.exception and not at.error
    at.sidebar.radio[0].set_value("Participant Report").run()
    assert not at.exception
    assert {m.label for m in at.metric} == {"Asha", "Ben", "Chen"}


def _analyze_page():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    at.sidebar.radio[0].set_value("Analyze Discussion").run()
    return at


def _click(at, label):
    [b for b in at.button if b.label.startswith(label)][0].click().run()


def test_demo_workflow_is_labelled_demo_data():
    at = _analyze_page()
    _click(at, "Load demo transcript")
    assert any("DEMO DATA" in w.value for w in at.warning)
    [c for c in at.checkbox if c.label.startswith("Use keyword")][0].set_value(True)
    _click(at, "Run analysis")
    assert not at.exception and not at.error
    at.sidebar.radio[0].set_value("Participant Report").run()
    assert not at.exception
    assert any("DEMO DATA" in w.value for w in at.warning)


def test_missing_topic_shows_error_not_crash():
    at = _analyze_page()
    _click(at, "Load demo transcript")
    at.text_input[0].set_value("")
    [c for c in at.checkbox if c.label.startswith("Use keyword")][0].set_value(True)
    _click(at, "Run analysis")
    assert not at.exception
    assert any("topic" in e.value.lower() for e in at.error)


def test_empty_transcript_shows_error_not_crash():
    at = _analyze_page()
    _click(at, "Load demo transcript")
    at.text_input[0].set_value("Some topic")
    # wipe every text cell through the editor-free path: run with an empty-text frame
    at.session_state["segments"] = [{"start": None, "end": None, "speaker": "A", "text": "  "}]
    [c for c in at.checkbox if c.label.startswith("Use keyword")][0].set_value(True)
    _click(at, "Run analysis")
    assert not at.exception
    assert at.error


def test_report_page_empty_state():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    at.sidebar.radio[0].set_value("Participant Report").run()
    assert not at.exception and at.info


def test_privacy_notice_is_shown_on_home():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert any("consent" in i.value.lower() and "best-effort" in i.value.lower() for i in at.info)
