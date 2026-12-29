import sqlite3

import pytest

from modules import pipeline, report, storage


def test_pipeline_end_to_end(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    assert set(res["scores"]) == {"Asha", "Ben", "Chen"}
    assert all(res["feedback"][s] for s in res["feedback"])
    assert res["meta"]["embedder"].startswith("bag-of-words")


def test_pipeline_rejects_empty_transcript_and_topic(embedder):
    with pytest.raises(ValueError):
        pipeline.run_analysis([], "topic", embedder)
    with pytest.raises(ValueError):
        pipeline.run_analysis([{"start": None, "end": None, "speaker": "A", "text": "hi there"}], "", embedder)


def test_missing_speaker_labels_produce_warning(embedder):
    res = pipeline.run_analysis([{"start": 0, "end": 5, "speaker": "", "text": "AI will change many jobs soon"}],
                                "AI and jobs", embedder)
    assert any("No speaker labels" in w for w in res["warnings"])
    assert list(res["scores"]) == ["Unlabelled speaker"]


def test_feedback_has_evidence_and_no_personality_claims(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    for items in res["feedback"].values():
        for it in items:
            assert it["evidence"]
            assert not any(w in it["message"].lower() for w in ("confident", "intelligent", "hire", "personality"))


def test_csv_and_pdf_generation(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    csv = report.to_csv_bytes(res).decode()
    assert "# PARTICIPATION" in csv and "Asha" in csv and "# TURNS" in csv
    pdf = report.to_pdf_bytes(res)
    assert pdf[:4] == b"%PDF"


def test_pdf_handles_non_latin_text(embedder):
    segs = [{"start": 0, "end": 5, "speaker": "Anaïs", "text": "AI और नौकरियां will change jobs, for example 🚀 robots"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_storage_saves_results_not_audio(segments, embedder, tmp_path):
    db = tmp_path / "h.db"
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    sid = storage.save_session(res, db)
    assert storage.list_sessions(db)[0]["id"] == sid
    assert len(storage.session_results(sid, db)) == 3
    tables = {r[0] for r in sqlite3.connect(db).execute("select name from sqlite_master where type='table'")}
    assert not any("audio" in t for t in tables)
    storage.delete_all(db)
    assert storage.list_sessions(db) == []
