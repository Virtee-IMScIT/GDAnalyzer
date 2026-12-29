"""Final alignment pass: wording required by the project definition, evaluation-script honesty, history migration,
report failure containment and one scenario that triggers every example feedback rule."""
import importlib.util
import sqlite3
import sys

import pytest

import config
from modules import feedback, pipeline, relevance, report, storage
from modules import visual_analysis as va
from tests.test_app_workflow import go, new_app, run_demo, texts

SCORE_TEXT = ("Overall Practice Score is a transparent rule-based indicator calculated from measurable discussion "
              "features. It is not a trained ML prediction, hiring score, psychological assessment, or guarantee "
              "of interview performance.")
VIDEO_TEXT = ("Visual indicators describe the visible camera view and may be associated with speaker turns only when "
              "the user explicitly chooses that workflow.")


def seg(start, end, speaker, text, timing="measured"):
    return {"start": start, "end": end, "speaker": speaker, "text": text, "timing": timing}


# ------------------------------------------------------- required wording
def test_score_explanation_is_exact_and_everywhere(segments, embedder):
    assert feedback.SCORE_EXPLANATION == SCORE_TEXT
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    assert SCORE_TEXT in report.to_csv_bytes(res).decode()
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_dashboard_shows_score_explanation_and_workflow_and_prominent_privacy():
    at = go(new_app(), "Analyze Discussion")
    t = texts(at)
    assert "Workflow:" in t and "Download report" in t
    warn = " ".join(w.value for w in at.warning)                  # privacy notice is a warning box, not a small caption
    assert "identifiable faces" in warn and "best-effort" in warn and "consent" in warn.lower()
    run_demo(at)
    go(at, "Participant Report")
    assert SCORE_TEXT in texts(at)


def test_single_camera_statement_exact_text_everywhere(segments, embedder):
    assert va.VIDEO_VIEW_NOTE.startswith(VIDEO_TEXT)
    raw = {"status": "ok", "interval": 1.0, "warnings": [],
           "samples": [{"t": float(i), "luma": 128, "faces": 1, "frontal": True, "face": (.5, .5, .2, .2)} for i in range(20)]}
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, visual_raw=raw)
    assert VIDEO_TEXT in report.to_csv_bytes(res).decode()


def test_visual_disclaimer_contains_the_required_sentence():
    assert ("These indicators are automated estimates for practice and demonstration. They are not psychological "
            "assessments, hiring decisions, or definitive measures of ability.") in va.VISUAL_DISCLAIMER


# ------------------------------------------------- time slot + pause fields
def test_over_slot_and_long_pause_fields_in_report_frames(embedder):
    segs = [seg(0, 60, "A", "word " * 60), seg(66, 140, "A", "more words " * 40), seg(140, 150, "B", "short reply here today")]
    res = pipeline.run_analysis(segs, "words", embedder, slot_seconds=120, fixed_slots=True)
    pf = report.participation_frame(res).set_index("speaker")
    assert pf.loc["A", "over_slot"] == True and pf.loc["B", "over_slot"] == False        # noqa: E712
    assert pf.loc["A", "utilization_label"] == "Speaking-slot utilization"
    assert report.speech_frame(res).set_index("speaker").loc["A", "pause_long_count"] == 1       # one 6 s pause
    assert "over_slot" in report.to_csv_bytes(res).decode()


def test_example_from_spec_100_of_120_seconds(embedder):
    res = pipeline.run_analysis([seg(0, 100, "A", "word " * 100), seg(100, 120, "B", "other words here now")],
                                "word", embedder, slot_seconds=120)
    t = res["indicators"]["A"]["speech"]["time"]
    assert (t["allocated_seconds"], t["used_seconds"]) == (120, 100)
    assert round(t["utilization_pct"], 1) == 83.3 and t["remaining_seconds"] == 20 and not t["over_slot"]


# ------------------------------------------ feedback examples from the spec
def test_each_example_feedback_rule_fires_with_evidence(embedder):
    on_topic = "AI will change jobs because automation grows and new jobs appear in many industries"
    segs = [
        seg(0, 12, "Asha", "Um, so, um, I think, uh, AI will change jobs um because uh automation grows quickly in many industries around the world"),
        seg(12, 18, "Ben", "AI and jobs matter because automation changes work for many people in industries"),
        seg(18, 40, "Asha", "However, um, jobs will change, uh, because automation, like, grows quickly in every industry we know about today"),
        seg(40, 46, "Ben", on_topic),
        seg(46, 70, "Asha", "Actually, um, automation will change jobs, uh, because machines do repetitive work in factories and offices"),
        seg(70, 76, "Ben", on_topic),
        seg(76, 100, "Asha", "So, um, jobs change because, uh, automation grows and workers need new skills in the future of work"),
        seg(100, 106, "Ben", on_topic),
        seg(112, 118, "Ben", on_topic),                                    # 6 s measured pause by Ben
        seg(118, 124, "Chen", "My favourite sport is cricket and I like football too"),
    ]
    res = pipeline.run_analysis(segs, "Will AI replace human jobs?", embedder, slot_seconds=120)
    msgs = {spk: [i["message"].lower() for i in items] for spk, items in res["feedback"].items()}
    allmsgs = " ".join(" ".join(m) for m in msgs.values())
    assert any("held a large share" in m for m in msgs["Asha"])                        # high speaking share
    assert any("a little more often" in m for m in msgs["Chen"]) or any("more often" in m for m in msgs["Chen"])
    assert any("filler" in m for m in msgs["Asha"])                                    # high filler rate
    assert any("pauses were long" in m for m in msgs["Ben"])                           # long pauses
    assert any("weakly connected" in m for m in msgs["Chen"])                          # low relevance
    assert any("similar to earlier ones" in m for m in msgs["Ben"])                    # repeated contribution
    for items in res["feedback"].values():
        for it in items:
            assert it["evidence"].strip()
    for banned in ("confident", "nervous", "leader", "intelligen", "hire", "employab", "personality"):
        assert banned not in allmsgs


# ------------------------------------------------ evaluation script honesty
def test_evaluation_script_fails_politely_without_the_real_model(monkeypatch, capsys):
    def boom(*a, **k):
        raise RuntimeError("sentence-transformers is not installed. Run: pip install sentence-transformers")
    monkeypatch.setattr(relevance, "SentenceTransformerEmbedder", boom)
    monkeypatch.setattr(sys, "argv", ["evaluate_relevance.py"])
    spec = importlib.util.spec_from_file_location("eval_script", config.BASE_DIR / "scripts" / "evaluate_relevance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with pytest.raises(SystemExit) as exc:
        mod.main()
    msg = str(exc.value)
    assert "NOT YET EVALUATED" in msg and "Traceback" not in msg and "not installed" in msg
    assert not (config.BASE_DIR / "assets" / "evaluation_results.json").exists()


# ---------------------------------------------------- history migration
def test_old_history_database_is_migrated_and_progress_includes_fluency(segments, embedder, tmp_path):
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)                                        # schema written by the previous version
    conn.executescript("""CREATE TABLE sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, topic TEXT,
        n_speakers INTEGER, meta TEXT);
        CREATE TABLE participant_results (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER, speaker TEXT,
        turns INTEGER, words INTEGER, speaking_seconds REAL, overall REAL, relevance REAL, participation REAL,
        structure REAL, initiative REAL);
        INSERT INTO sessions (created_at, topic, n_speakers, meta) VALUES ('2026-01-01', 'old', 1, '{}');
        INSERT INTO participant_results (session_id, speaker, turns, words, overall) VALUES (1, 'Asha', 2, 50, 60.0);""")
    conn.commit()
    conn.close()
    assert storage.list_sessions(db)[0]["topic"] == "old"             # old data still readable after migration
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder,
                                weights=dict(config.SCORE_WEIGHTS, speech_quality=0.2))
    storage.save_session(res, db)
    hist = storage.participant_history("Asha", db)
    assert len(hist) == 2 and hist[0]["speech_quality"] is None and "speech_quality" in hist[1]


def test_progress_chart_offers_speech_fluency_option():
    at = go(new_app(), "Analyze Discussion")
    for _ in range(2):
        at = go(at, "Analyze Discussion")
        run_demo(at, save=True)
    go(at, "Session History")
    assert not at.exception
    multis = [m for m in at.multiselect if m.label == "Show"]
    assert multis and "Speech Fluency Indicator" in multis[0].options


# ---------------------------------------------------- report failure
def test_report_failure_is_contained_and_other_format_still_offered(monkeypatch):
    at = go(new_app(), "Analyze Discussion")
    run_demo(at)
    monkeypatch.setattr(report, "to_pdf_bytes", lambda r: (_ for _ in ()).throw(RuntimeError("pdf engine broke")))
    go(at, "Participant Report")
    assert not at.exception
    assert any("PDF report could not be generated" in e.value for e in at.error)
    assert len(at.get("download_button")) == 1                           # CSV still works
    assert "pdf engine broke" not in texts(at)                           # no raw exception text for the user


def test_database_failure_is_contained_on_save(monkeypatch, tmp_path):
    bad = tmp_path / "dir.db"
    bad.mkdir()
    monkeypatch.setattr(config, "DB_PATH", bad)
    at = go(new_app(), "Analyze Discussion")
    run_demo(at, save=True)
    assert not at.exception and at.session_state["result"]                # analysis still completed
    assert any("history could not be saved" in w.value for w in at.warning)
