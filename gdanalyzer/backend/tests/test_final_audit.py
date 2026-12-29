"""Final audit: settings validation, evaluation tooling, history summary/progress, report content."""
import json

import pandas as pd
import pytest

import config
from modules import feedback, pipeline, relevance, report, scoring, storage
from modules import transcription as tr


# --------------------------------------------------------------- weights
def test_validate_weights_normalises_to_one():
    w = scoring.validate_weights({"relevance": 2, "participation": 1, "structure": 1, "initiative": 0})
    assert sum(w.values()) == pytest.approx(1.0) and w["relevance"] == pytest.approx(0.5)


def test_default_weights_validate_unchanged():
    assert scoring.validate_weights() == pytest.approx(config.SCORE_WEIGHTS)


@pytest.mark.parametrize("bad", [
    {"relevance": -1, "participation": 1, "structure": 1, "initiative": 1},
    {"relevance": "high", "participation": 1, "structure": 1, "initiative": 1},
    {"relevance": True, "participation": 1, "structure": 1, "initiative": 1},
    {"relevance": float("nan"), "participation": 1, "structure": 1, "initiative": 1},
    {"relevance": 0, "participation": 0, "structure": 0, "initiative": 0},
    {"relevance": 1, "participation": 1, "structure": 1, "initiative": 1, "charisma": 1},
])
def test_invalid_weights_rejected(bad):
    with pytest.raises(ValueError):
        scoring.validate_weights(bad)


def test_pipeline_rejects_invalid_weights(segments, embedder):
    with pytest.raises(ValueError):
        pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder,
                              weights={"relevance": -1, "participation": 1, "structure": 1, "initiative": 1})


def test_weights_in_result_are_normalised(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder,
                                weights={"relevance": 4, "participation": 3, "structure": 2, "initiative": 1})
    assert sum(res["meta"]["weights"].values()) == pytest.approx(1.0)


# ------------------------------------------------------------ thresholds
@pytest.mark.parametrize("rel,bor", [(0.3, 0.5), (1.2, 0.3), (0.5, -0.1), ("x", 0.1)])
def test_invalid_thresholds_rejected(rel, bor, segments, embedder):
    with pytest.raises(ValueError, match="thresholds"):
        relevance.validate_thresholds(rel, bor)
    with pytest.raises(ValueError):
        pipeline.run_analysis(segments, "topic", embedder, relevant_threshold=rel, borderline_threshold=bor)


def test_equal_and_boundary_thresholds_allowed():
    assert relevance.validate_thresholds(0.4, 0.4) == (0.4, 0.4)
    assert relevance.validate_thresholds(1, 0) == (1.0, 0.0)


# --------------------------------------------------- temp-file honesty
def test_delete_quietly_reports_failure(monkeypatch, tmp_path):
    f = tmp_path / "a.wav"
    f.write_bytes(b"x")
    assert tr.delete_quietly(str(f)) is True and not f.exists()
    assert tr.delete_quietly(str(f)) is True            # already gone

    def boom(path):
        raise PermissionError("locked")
    monkeypatch.setattr(tr.os, "remove", boom)
    assert tr.delete_quietly(str(f)) is False


# ------------------------------------------------- evaluation tooling
def _eval_frame(**cols):
    base = {"topic": ["T"] * 4, "text": list("abcd"), "human_label": [1, 1, 0, 0]}
    base.update(cols)
    return pd.DataFrame(base)


def test_annotator_agreement_is_computed_from_actual_labels():
    df = _eval_frame(annotator_a=[1, 1, 0, 0], annotator_b=[1, 0, 0, 0])
    ag = relevance.annotator_agreement(df)
    assert ag["n"] == 4 and ag["percent_agreement"] == 75.0
    assert ag["cohen_kappa"] == pytest.approx(0.5)


def test_agreement_is_none_without_two_annotators_or_overlap():
    assert relevance.annotator_agreement(_eval_frame()) is None
    assert relevance.annotator_agreement(_eval_frame(annotator_a=[1, None, None, None],
                                                     annotator_b=[None, 1, None, None])) is None


def test_agreement_kappa_undefined_when_no_variation():
    df = _eval_frame(annotator_a=[1, 1, 1, 1], annotator_b=[1, 1, 1, 1])
    assert relevance.annotator_agreement(df)["cohen_kappa"] is None


def test_invalid_annotator_labels_rejected(tmp_path):
    f = tmp_path / "d.csv"
    _eval_frame(annotator_a=[1, 2, 0, 0], annotator_b=[1, 0, 0, 0]).to_csv(f, index=False)
    with pytest.raises(ValueError, match="annotator_a"):
        relevance.load_eval_dataset(f)


def test_evaluation_status_none_until_results_exist(tmp_path):
    assert relevance.load_evaluation_status(tmp_path / "missing.json") is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert relevance.load_evaluation_status(bad) is None
    ok = tmp_path / "ok.json"
    ok.write_text(json.dumps({"embedder": "m", "table": [], "evaluated_at": "x", "n_examples": 1,
                              "dataset": "d", "caveat": "c"}))
    assert relevance.load_evaluation_status(ok)["embedder"] == "m"


def test_repo_ships_without_fabricated_evaluation_results():
    assert not (config.BASE_DIR / "assets" / "evaluation_results.json").exists()


def test_shipped_dataset_is_labelled_synthetic():
    df = relevance.load_eval_dataset(config.BASE_DIR / "data" / "relevance_eval.csv")
    assert set(df["source"]) == {"synthetic-author"}
    assert not [c for c in df.columns if c.startswith("annotator_")]     # no invented annotator labels


# ------------------------------------------------ history summary / progress
def _session(embedder, db, names=("Asha", "Ben")):
    segs = [{"start": 0, "end": 10, "speaker": names[0], "text": "AI will change jobs because automation grows fast"},
            {"start": 10, "end": 20, "speaker": names[1], "text": "However new jobs such as data roles will appear"},
            {"start": 20, "end": 30, "speaker": "", "text": "Unlabelled words that nobody has assigned yet"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    return res, storage.save_session(res, db)


def test_history_summary_has_average_score(embedder, tmp_path):
    db = tmp_path / "h.db"
    res, sid = _session(embedder, db)
    row = storage.list_sessions(db)[0]
    scored = [s["overall"] for s in res["scores"].values() if s["overall"] is not None]
    assert row["id"] == sid and row["n_speakers"] == 3
    assert row["avg_score"] == pytest.approx(round(sum(scored) / len(scored), 1), abs=0.11)


def test_participant_names_exclude_unlabelled_and_history_is_ordered(embedder, tmp_path):
    db = tmp_path / "h.db"
    _, s1 = _session(embedder, db)
    _, s2 = _session(embedder, db)
    assert storage.participant_names(db) == ["Asha", "Ben"]
    hist = storage.participant_history("Asha", db)
    assert [h["session_id"] for h in hist] == [s1, s2]
    assert storage.participant_history("Nobody", db) == []


def test_history_stores_no_audio_columns(embedder, tmp_path):
    import sqlite3
    db = tmp_path / "h.db"
    _session(embedder, db)
    cols = {r[1] for t in ("sessions", "participant_results")
            for r in sqlite3.connect(db).execute(f"pragma table_info({t})")}
    assert not {c for c in cols if "audio" in c or "blob" in c}


# ------------------------------------------------------------ report content
def test_csv_contains_method_thresholds_weights_feedback_and_warnings(embedder):
    segs = [{"start": None, "end": None, "speaker": "", "text": "AI will change jobs because automation grows"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder, relevant_threshold=0.5, borderline_threshold=0.2)
    csv = report.to_csv_bytes(res).decode()
    for needle in ("relevant >= 0.5", "borderline >= 0.2", "Score weights", "# FEEDBACK", "Warning:",
                   feedback.STRUCTURE_NOTE, feedback.INITIATIVE_NOTE, feedback.REPETITION_NOTE, feedback.SIMILARITY_NOTE):
        assert needle in csv, needle


def test_feedback_frame_has_message_and_evidence(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    fb = report.feedback_frame(res)
    assert len(fb) and (fb["evidence"].str.len() > 0).all() and (fb["message"].str.len() > 0).all()


def test_non_latin_and_long_text_in_csv_and_pdf(embedder):
    text = "AI और नौकरियां " + "very long sentence about jobs " * 80
    res = pipeline.run_analysis([{"start": 0, "end": 30, "speaker": "अनिका", "text": text}], "AI and jobs", embedder)
    assert "अनिका" in report.to_csv_bytes(res).decode()
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_report_with_missing_timestamps(embedder):
    segs = [{"start": None, "end": None, "speaker": "A", "text": "AI will change many jobs soon"},
            {"start": None, "end": None, "speaker": "B", "text": "New jobs such as AI trainers will appear"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    assert res["share_column"] == "word_share_pct"
    assert report.to_pdf_bytes(res)[:4] == b"%PDF" and report.to_csv_bytes(res)


def test_feedback_never_makes_personal_judgements(segments, embedder):
    banned = ("confident", "confidence", "intelligen", "personality", "leader", "hire", "employ", "suitable",
              "smart")  # "weakly connected" describes a contribution, not a person
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    for items in res["feedback"].values():
        for it in items:
            low = (it["message"] + " " + it["evidence"]).lower()
            # evidence may *deny* leadership/confidence claims; messages may not make them
            assert not any(b in it["message"].lower() for b in banned), it["message"]
            assert "not a measure of" in low or "leader" not in low
