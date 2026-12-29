"""Reports with the new indicator sections, and the dashboard / video workflow through the real Streamlit app."""
import pandas as pd
import pytest

from modules import feedback, pipeline, report
from modules import transcription as tr
from modules import visual_analysis as va
from tests.test_app_workflow import FakeModel, box, button, go, new_app, run_demo, texts

SECTIONS = ["# PARTICIPATION", "# OVERALL PRACTICE SCORE", "# SPEECH QUALITY", "# CONTENT ANALYSIS", "# TEXT TONE",
            "# VISUAL INDICATORS", "# FEEDBACK", "# LIMITATIONS", "# TURNS"]


def raw_visual():
    s = lambda t: {"t": float(t), "luma": 128, "faces": 1, "frontal": True, "face": (0.5, 0.5, 0.2, 0.2)}
    return {"status": "ok", "interval": 1.0, "warnings": [], "samples": [s(i) for i in range(20)],
            "capabilities": {}, "analysed_seconds": 20.0}


# ------------------------------------------------------------------ reports
def test_csv_has_every_requested_section_in_order(segments, embedder):
    csv = report.to_csv_bytes(pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)).decode()
    positions = [csv.index(s) for s in SECTIONS]
    assert positions == sorted(positions)


def test_csv_new_fields_present_and_parseable(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, slot_seconds=60)
    csv = report.to_csv_bytes(res).decode()
    for field in ("wpm", "fillers_per_100_words", "pause_note", "speech_fluency_indicator", "utilization_pct",
                  "allocated_seconds", "vocabulary_diversity_ttr", "novelty_indicator_pct_new", "positive_pct",
                  "overall_practice_score", "structure_heuristic"):
        assert field in csv, field
    assert report.speech_frame(res).shape[0] == 3 and report.tone_frame(res).shape[0] == 3
    assert (report.participation_frame(res)["allocated_seconds"].dropna() == 60).all()


def test_csv_values_come_from_measurements_not_invented(embedder):
    segs = [{"start": 0, "end": 30, "speaker": "A", "text": "Um " + "word " * 59, "timing": "estimated"},
            {"start": 30, "end": 60, "speaker": "B", "text": "other words " * 20, "timing": "estimated"}]
    res = pipeline.run_analysis(segs, "words", embedder, slot_seconds=120)
    sp = report.speech_frame(res).set_index("speaker")
    assert sp.loc["A", "filler_count"] == 1 and sp.loc["A", "words"] == 60
    assert sp.loc["A", "wpm"] == pytest.approx(120.0)                      # 60 words in 30 s
    assert pd.isna(sp.loc["A", "pause_count"])                             # estimated timing -> no invented pauses
    util = report.participation_frame(res).set_index("speaker").loc["A", "utilization_pct"]
    assert util == pytest.approx(25.0)


def test_empty_values_and_missing_timestamps_in_reports(embedder):
    res = pipeline.run_analysis([{"start": None, "end": None, "speaker": "A", "text": "short"}], "topic words", embedder)
    csv = report.to_csv_bytes(res).decode()
    assert all(s in csv for s in SECTIONS) and report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_empty_results_report_all_sections():
    empty = {"topic": "t", "warnings": [], "turns": [], "relevance_rows": [], "scores": {}, "feedback": {},
             "participation": pd.DataFrame(columns=["speaker", "turns", "words", "speaking_seconds", "time_share_pct",
                                                    "word_share_pct", "first_turn_index"]),
             "meta": {"generated_at": "now", "embedder": "x", "relevant_threshold": .4, "borderline_threshold": .3,
                      "weights": {"relevance": 1.0}}}
    csv = report.to_csv_bytes(empty).decode()
    assert all(s in csv for s in SECTIONS)
    assert report.to_pdf_bytes(empty)[:4] == b"%PDF"


def test_unicode_in_new_sections(embedder):
    segs = [{"start": 0, "end": 30, "speaker": "अनिका", "text": "AI और नौकरियां बदलेंगी, um, क्योंकि technology तेज़ है। यह अच्छा है।"},
            {"start": 30, "end": 60, "speaker": "José", "text": "La automatización cambiará muchos trabajos, pero también creará otros nuevos."}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    csv = report.to_csv_bytes(res).decode()
    assert "अनिका" in csv and "José" in csv and report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_demo_marking_on_every_report_format(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, is_demo=True)
    assert "DEMO DATA" in report.to_csv_bytes(res).decode()


def test_limitations_section_contains_the_required_disclaimer(segments, embedder):
    csv = report.to_csv_bytes(pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)).decode()
    assert feedback.INDICATOR_DISCLAIMER in csv and feedback.TONE_NOTE in csv and va.VISUAL_DISCLAIMER in csv
    assert "not psychological assessments, hiring decisions, or definitive measures of ability" in csv


def test_new_feedback_is_evidence_linked_and_not_personal(embedder):
    segs = [{"start": 0, "end": 10, "speaker": "A", "text": "Um, so, um, I think, uh, jobs will change um because uh of AI and um stuff happening in many companies around the world today", "timing": "estimated"},
            {"start": 10, "end": 90, "speaker": "B", "text": "AI changes jobs however new jobs appear and workers should retrain because skills matter", "timing": "estimated"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder, slot_seconds=120)
    msgs = {i["message"]: i["evidence"] for i in res["feedback"]["A"]}
    assert any("filler" in m.lower() for m in msgs)
    assert any("allotted" in m.lower() or "speaking time" in m.lower() for m in msgs)
    for items in res["feedback"].values():
        for it in items:
            low = it["message"].lower()
            assert it["evidence"] and not any(w in low for w in ("nervous", "confident", "aggressive", "stressed", "intelligent"))


# --------------------------------------------------------------- dashboard
def test_dashboard_shows_all_indicator_sections_for_demo():
    at = go(new_app(), "Analyze Discussion")
    run_demo(at)
    res = at.session_state["result"]
    assert res["indicators"]["Asha"]["speech"]["fillers"]["count"] == 2        # "um" and "uh" in the invented demo
    assert res["indicators"]["Ben"]["speech"]["fillers"]["count"] == 1         # ", you know,"
    go(at, "Participant Report")
    assert not at.exception
    t = texts(at)
    for needle in ("Time slot", "Speech quality", "Content analysis", "Text tone", "Time Utilization Indicator",
                   "Speech Fluency Indicator", "Text Tone Indicator", feedback.INDICATOR_DISCLAIMER):
        assert needle in t, needle
    assert "Visual indicators" not in t                                           # no video -> no visual section
    assert len(at.get("plotly_chart")) >= 6


def test_slot_settings_flow_into_results():
    at = go(new_app(), "Analyze Discussion")
    [n for n in at.sidebar.number_input if n.label.startswith("Allotted")][0].set_value(60).run()
    [c for c in at.sidebar.checkbox if c.label.startswith("This discussion used fixed")][0].set_value(True).run()
    run_demo(at)
    res = at.session_state["result"]
    assert res["settings"]["slot_seconds"] == 60 and res["settings"]["fixed_slots"] is True
    assert res["indicators"]["Asha"]["speech"]["time"]["label"] == "Speaking-slot utilization"


def test_default_slot_is_two_minutes():
    at = go(new_app(), "Analyze Discussion")
    assert [n for n in at.sidebar.number_input if n.label.startswith("Allotted")][0].value == 120


def test_home_lists_feature_availability_and_strong_privacy_text():
    at = new_app()
    t = texts(at)
    assert "What is available on this computer" in t and len(at.dataframe) >= 1
    for needle in ("identifiable faces", "consent", "best-effort", "not kept by the app after processing"):
        assert needle in t, needle


# ------------------------------------------------------------- video flow
def video_flow(monkeypatch, analyze, consent_video=True):
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel("ok"))
    calls = []
    monkeypatch.setattr(va, "analyze_video", lambda *a, **k: calls.append(1) or analyze(*a, **k))
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("talk.mp4", b"fakevideo", "video/mp4")).run()
    box(at, "Also run optional visual").set_value(True).run()
    if consent_video:
        box(at, "Everyone visible").set_value(True).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    return at, calls


def test_video_flow_end_to_end_with_visual_section(monkeypatch):
    at, calls = video_flow(monkeypatch, lambda *a, **k: raw_visual())
    assert calls and at.session_state["visual_raw"]["status"] == "ok" and not at.exception
    assert any("who is on camera" in m.value for m in at.markdown)
    at.text_input[0].set_value("Will AI replace human jobs?")
    box(at, "Use keyword").set_value(True).run()
    [r for r in at.radio if r.label == "Attribute the video indicators to"][0].set_value("Camera follows the speaker").run()
    button(at, "Run analysis").click().run()
    assert not at.exception and not at.error
    assert at.session_state["result"]["visual"]["mode"] == "speaker_turns"
    go(at, "Participant Report")
    t = texts(at)
    assert "Visual indicators (optional, experimental)" in t and va.VISUAL_DISCLAIMER in t


def test_video_without_video_consent_does_not_run_visual_analysis(monkeypatch):
    at, calls = video_flow(monkeypatch, lambda *a, **k: raw_visual(), consent_video=False)
    assert calls == [] and at.session_state["visual_raw"] is None
    assert at.session_state["segments"]                                        # audio analysis still proceeds


def test_missing_opencv_does_not_break_audio_analysis(monkeypatch):
    def missing(*a, **k):
        raise va.VisualUnavailable("This optional analysis is unavailable because the required dependency (OpenCV) is not installed.")
    at, _ = video_flow(monkeypatch, missing)
    assert not at.exception and any("not installed" in w.value for w in at.warning)
    assert at.session_state["visual_raw"]["status"] == "unavailable" and at.session_state["segments"]
    at.text_input[0].set_value("Will AI replace human jobs?")
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    assert not at.exception and not at.error
    go(at, "Participant Report")
    assert "Visual analysis was not performed" in texts(at)


def test_invalid_video_is_skipped_with_friendly_message(monkeypatch):
    def invalid(*a, **k):
        raise va.VisualError("This video could not be opened. It may be corrupted or use an unsupported codec.")
    at, _ = video_flow(monkeypatch, invalid)
    assert not at.exception and any("Visual analysis was skipped" in w.value for w in at.warning)
    assert at.session_state["segments"] and "Traceback" not in texts(at)


def test_unexpected_video_error_is_contained(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("segfault-ish")
    at, _ = video_flow(monkeypatch, boom)
    assert not at.exception and any("failed unexpectedly" in w.value for w in at.warning)
    assert at.session_state["segments"]


def test_audio_file_shows_no_video_options():
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("talk.wav", b"RIFFfake", "audio/wav")).run()
    assert not [c for c in at.checkbox if c.label.startswith("Also run optional visual")]
