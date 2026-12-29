"""Final v4 pass: measured/estimated labelling, comparison-unavailable notice, evaluation script outputs,
optional-dependency edge cases and wording checks."""
import importlib.util
import shutil
import sys

import pytest

import config
from modules import pipeline, relevance, report
from modules import visual_analysis as va
from tests.test_app_workflow import box, button, go, new_app, texts


def seg(start, end, speaker, text, timing="measured"):
    return {"start": start, "end": end, "speaker": speaker, "text": text, "timing": timing}


# ------------------------------------------ MEASURED / ESTIMATED / UNAVAILABLE
def test_timing_labels_in_report_frames_and_legend(embedder):
    measured = [seg(0, 20, "A", "first speaker talks about jobs and AI here"), seg(20, 40, "B", "second speaker replies about AI")]
    estimated = [dict(s, timing="estimated") for s in measured]
    none = [{"start": None, "end": None, "speaker": "A", "text": "no timing at all for this line"},
            {"start": None, "end": None, "speaker": "B", "text": "nor for this other line"}]
    for segs, label in ((measured, "MEASURED"), (estimated, "ESTIMATED"), (none, "UNAVAILABLE")):
        res = pipeline.run_analysis(segs, "AI and jobs", embedder)
        assert set(report.speech_frame(res)["timing_basis"]) == {label}
        assert set(report.participation_frame(res)["timing_basis"]) == {label}
    csv = report.to_csv_bytes(res).decode()
    assert "Data quality legend" in csv and "MEASURED" in csv and "ESTIMATED" in csv and "EXPERIMENTAL" in csv


def test_dashboard_labels_estimated_timing_for_demo():
    at = go(new_app(), "Analyze Discussion")
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    go(at, "Participant Report")
    t = texts(at)
    assert "ESTIMATED" in t and "MEASURED" in t and "UNAVAILABLE" in t           # explained in the caption
    frames = [df.value for df in at.dataframe]
    assert any("timing_basis" in f.columns and set(f["timing_basis"]) == {"ESTIMATED"} for f in frames)


def test_audio_measured_timestamps_enable_pauses_and_are_marked_measured(embedder):
    segs = [seg(0, 10, "A", "word " * 30), seg(14, 24, "A", "more " * 30), seg(24, 30, "B", "reply " * 12)]
    res = pipeline.run_analysis(segs, "words", embedder)
    sp = report.speech_frame(res).set_index("speaker")
    assert sp.loc["A", "timing_basis"] == "MEASURED" and sp.loc["A", "pause_count"] == 1


# --------------------------------------- participant comparison unavailable
def test_unlabelled_only_transcript_marks_comparison_unavailable():
    at = go(new_app(), "Analyze Discussion")
    [r for r in at.radio if r.label == "Input"][0].set_value("Paste labelled transcript").run()
    box(at, "I confirm").set_value(True).run()
    at.text_input[0].set_value("Will AI replace human jobs?")
    at.text_area[0].set_value("AI will change many jobs because automation grows and new roles appear in industries").run()
    button(at, "Load transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    go(at, "Participant Report")
    assert not at.exception
    assert "Participant comparison unavailable" in texts(at)
    res = at.session_state["result"]
    assert list(res["scores"]) == [config.UNKNOWN_SPEAKER]
    assert res["scores"][config.UNKNOWN_SPEAKER]["participation"] is None and res["scores"][config.UNKNOWN_SPEAKER]["initiative"] is None


def test_comparison_notice_absent_when_two_speakers_labelled():
    at = go(new_app(), "Analyze Discussion")
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    go(at, "Participant Report")
    assert "Participant comparison unavailable" not in texts(at)


# ------------------------------------------------------ one-camera wording
def test_one_camera_statement_has_both_required_sentences():
    note = va.VIDEO_VIEW_NOTE
    assert "describe the visible camera view" in note
    assert "cannot reliably identify which participant is speaking unless the user explicitly provides that association" in note
    assert "does not match faces to speakers" in note


# --------------------------------------------------- optional dependencies
def test_corrupt_mediapipe_model_files_are_reported_not_fatal(tmp_path, monkeypatch):
    pytest.importorskip("mediapipe")
    cv2 = pytest.importorskip("cv2")
    pytest.importorskip("numpy")
    skdata = pytest.importorskip("skimage.data")
    bad_hand, bad_pose = tmp_path / "hand.task", tmp_path / "pose.task"
    bad_hand.write_bytes(b"this is not a model" * 20)
    bad_pose.write_bytes(b"neither is this" * 20)
    monkeypatch.setattr(config, "MEDIAPIPE_HAND_MODEL", bad_hand)
    monkeypatch.setattr(config, "MEDIAPIPE_POSE_MODEL", bad_pose)
    face = cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)
    path = str(tmp_path / "v.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (512, 512))
    for _ in range(60):
        writer.write(face)
    writer.release()
    raw = va.analyze_video(path)
    assert raw["status"] == "ok" and not raw["capabilities"]["hands"] and not raw["capabilities"]["posture"]
    assert sum("model could not be loaded" in w for w in raw["warnings"]) == 2
    s = va.summarize_samples(raw["samples"], raw["interval"])
    assert s["face_visibility_pct"] == 100 and s["hand_movement"] is None and s["posture"] is None


def test_expression_requested_without_deepface_warns(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    pytest.importorskip("numpy")
    skdata = pytest.importorskip("skimage.data")
    monkeypatch.setattr(va, "availability", lambda: {"opencv": True, "mediapipe": False, "deepface": False,
                                                    "hand_model": False, "pose_model": False})
    face = cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)
    path = str(tmp_path / "v.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (512, 512))
    for _ in range(40):
        writer.write(face)
    writer.release()
    raw = va.analyze_video(path, use_expression=True)
    assert any("DeepFace package is not installed" in w for w in raw["warnings"]) and not raw["capabilities"]["expression"]


# ------------------------------------------------------ evaluation script
def _load_script():
    spec = importlib.util.spec_from_file_location("eval_script_v4", config.BASE_DIR / "scripts" / "evaluate_relevance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_evaluation_script_reports_not_run_with_reason(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("sentence-transformers is not installed.")
    monkeypatch.setattr(relevance, "SentenceTransformerEmbedder", boom)
    monkeypatch.setattr(sys, "argv", ["evaluate_relevance.py"])
    with pytest.raises(SystemExit) as exc:
        _load_script().main()
    msg = str(exc.value)
    assert msg.startswith("Real model evaluation: NOT RUN") and "Reason: dependency/model unavailable" in msg
    assert "NOT YET EVALUATED" in msg


def test_evaluation_script_real_path_writes_results_and_predictions_from_labels(monkeypatch, tmp_path, capsys):
    """Runs the non-demo code path with a stand-in embedder, in a temp folder (nothing is written to the repo)."""
    script = _load_script()                                   # resolve the script path before redirecting BASE_DIR
    (tmp_path / "data").mkdir()
    (tmp_path / "assets").mkdir()
    shutil.copy(config.BASE_DIR / "data" / "relevance_eval.csv", tmp_path / "data" / "relevance_eval.csv")
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    monkeypatch.setattr(relevance, "SentenceTransformerEmbedder", relevance.BagOfWordsEmbedder)
    monkeypatch.setattr(sys, "argv", ["evaluate_relevance.py"])
    script.main()
    import json
    import pandas as pd
    results = json.loads((tmp_path / "assets" / "evaluation_results.json").read_text())
    preds = pd.read_csv(tmp_path / "assets" / "evaluation_predictions.csv")
    assert list(preds.columns) == ["topic", "text", "human_label", "similarity", "ai_label"]
    truth = pd.read_csv(tmp_path / "data" / "relevance_eval.csv")
    assert preds["human_label"].tolist() == truth["human_label"].tolist()           # labels come from the dataset
    assert results["n_examples"] == len(truth) and len(results["table"]) == 8
    row = results["table"][0]                                                       # recompute independently
    from sklearn.metrics import f1_score
    assert row["f1"] == pytest.approx(f1_score(preds["human_label"], preds["similarity"] >= row["threshold"]), abs=1e-3)


def test_repo_has_no_shipped_evaluation_outputs():
    assert not (config.BASE_DIR / "assets" / "evaluation_results.json").exists()
    assert not (config.BASE_DIR / "assets" / "evaluation_predictions.csv").exists()


# ----------------------------------------------------------- wording audit
def _repo_text(*suffixes):
    root = config.BASE_DIR
    for p in root.rglob("*"):
        if p.suffix in suffixes and "tests" not in p.parts and "__pycache__" not in p.parts and "venv" not in p.parts:
            yield p, p.read_text(encoding="utf-8", errors="ignore")


def test_no_psychological_or_overclaiming_statements_in_shipped_text():
    affirmative = ("you are nervous", "you are confident", "you are stressed", "you are aggressive",
                   "100% accurate", "guaranteed accuracy", "detects your confidence", "ai detected your",
                   "will get selected", "you will fail", "suitable for this job")
    for path, text in _repo_text(".py", ".md", ".csv", ".txt"):
        low = text.lower()
        for phrase in affirmative:
            assert phrase not in low, f"{phrase!r} in {path}"


def test_readme_labels_and_no_claimed_measured_accuracy():
    readme = (config.BASE_DIR / "README.md").read_text(encoding="utf-8")
    for label in ("IMPLEMENTED", "OPTIONAL", "EXPERIMENTAL", "NOT VALIDATED", "FUTURE WORK"):
        assert label in readme
    assert "Not yet evaluated" in readme and "not a benchmark" in readme.lower()


def test_privacy_wording_makes_no_guaranteed_deletion_or_never_saved_claims():
    for path, text in _repo_text(".py", ".md"):
        low = text.lower()
        assert "permanently deleted" not in low and "guaranteed deletion" not in low, path
        assert "deleted immediately" not in low and "deleted right after" not in low, path
