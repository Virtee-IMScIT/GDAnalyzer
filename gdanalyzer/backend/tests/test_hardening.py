"""Edge cases, malformed input, config sanity and failure paths added in the final audit."""
import math

import pytest

import config
from modules import participation, pipeline, relevance, report, scoring, speaker_analysis as sa, storage
from modules import transcription as tr


# ---------------------------------------------------------------- config
def test_score_weights_are_valid_and_sum_to_one():
    assert set(config.SCORE_WEIGHTS) == set(scoring.DIMENSIONS)
    assert all(w >= 0 for w in config.SCORE_WEIGHTS.values())
    assert math.isclose(sum(config.SCORE_WEIGHTS.values()), 1.0)
    assert math.isclose(config.PARTICIPATION_SHARE_WEIGHT + config.PARTICIPATION_TURN_WEIGHT, 1.0)


def test_thresholds_are_ordered():
    assert 0 <= config.BORDERLINE_THRESHOLD <= config.RELEVANT_THRESHOLD <= 1
    assert config.RELEVANCE_FLOOR < config.RELEVANCE_CEIL


def test_scoring_is_deterministic(segments, embedder):
    a = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    b = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    assert a["scores"] == b["scores"]


# ------------------------------------------------- malformed / invalid input
def test_nan_none_and_junk_rows_are_cleaned():
    nan = float("nan")
    turns = sa.merge_turns([
        {"start": nan, "end": nan, "text": nan, "speaker": nan},       # empty text -> dropped
        {"start": nan, "end": nan, "text": "hello there friends", "speaker": nan},
        "junk", None, 42,
    ])
    assert len(turns) == 1
    assert turns[0]["speaker"] == "Unlabelled speaker"       # never the string "nan"
    assert turns[0]["start"] is None


def test_invalid_timestamps_do_not_create_durations():
    turns = sa.merge_turns([{"start": 10, "end": 5, "text": "a b c d", "speaker": "A"},
                            {"start": -3, "end": 4, "text": "e f g h", "speaker": "B"},
                            {"start": float("inf"), "end": 9, "text": "i j k l", "speaker": "C"}])
    assert all(t["duration"] is None for t in turns)
    assert not participation.durations_available(turns)
    df = participation.compute_participation(turns)
    assert df["speaking_seconds"].isna().all()
    assert participation.share_column(df) == "word_share_pct"


def test_overlapping_timestamps_still_give_valid_shares():
    turns = sa.merge_turns([{"start": 0, "end": 10, "text": "a b c d e", "speaker": "A"},
                            {"start": 5, "end": 12, "text": "f g h i j", "speaker": "B"}])
    df = participation.compute_participation(turns)
    assert abs(df["time_share_pct"].sum() - 100) < 0.2


def test_zero_length_segment_and_single_word():
    turns = sa.merge_turns([{"start": 3, "end": 3, "text": "ok", "speaker": "A"},
                            {"start": 3, "end": 9, "text": "this is a longer point", "speaker": "B"}])
    df = participation.compute_participation(turns)
    assert df.set_index("speaker").loc["A", "speaking_seconds"] == 0


def test_prose_with_colon_is_not_a_speaker():
    segs = sa.parse_labelled_transcript("One thing to note, however: this matters\nAsha: I agree with that point")
    assert segs[0]["speaker"] == "Unlabelled speaker"
    assert segs[1]["speaker"] == "Asha"


def test_pipeline_rejects_all_blank_transcript(embedder):
    with pytest.raises(ValueError):
        pipeline.run_analysis([{"start": None, "end": None, "speaker": "A", "text": "   "}], "topic", embedder)


# ----------------------------------------- unlabelled bucket is not a participant
def test_unlabelled_bucket_does_not_distort_fairness(embedder):
    segs = [{"start": 0, "end": 10, "speaker": "Asha", "text": "AI will change jobs because automation grows"},
            {"start": 10, "end": 20, "speaker": "Ben", "text": "AI will change jobs however new roles appear"},
            {"start": 20, "end": 60, "speaker": "", "text": "Some audio nobody has labelled yet at all here"}]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    assert res["scores"]["Unlabelled speaker"]["participation"] is None
    assert res["scores"]["Unlabelled speaker"]["initiative"] is None
    assert res["known_shares"] == {"Asha": 50.0, "Ben": 50.0}
    assert res["scores"]["Asha"]["participation"] is not None
    assert not any("share of" in i["message"].lower() for i in res["feedback"]["Unlabelled speaker"])


def test_single_labelled_speaker_warns(embedder):
    res = pipeline.run_analysis([{"start": 0, "end": 5, "speaker": "Asha", "text": "AI will change many jobs soon"}],
                                "AI and jobs", embedder)
    assert any("Only one labelled speaker" in w for w in res["warnings"])
    assert res["scores"]["Asha"]["participation"] is None


# ------------------------------------------------------------------ reports
def test_report_with_demo_flag(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, is_demo=True)
    assert "DEMO DATA" in report.to_csv_bytes(res).decode()
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_report_for_one_participant_and_unlabelled(embedder):
    one = pipeline.run_analysis([{"start": 0, "end": 5, "speaker": "Asha", "text": "AI will change many jobs soon"}],
                                "AI and jobs", embedder)
    none = pipeline.run_analysis([{"start": None, "end": None, "speaker": None, "text": "AI will change jobs a lot"}],
                                 "AI and jobs", embedder)
    for res in (one, none):
        assert "# PARTICIPATION" in report.to_csv_bytes(res).decode()
        assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_report_with_empty_data():
    empty = {"topic": "t", "warnings": [], "turns": [], "relevance_rows": [], "scores": {}, "feedback": {},
             "participation": participation.compute_participation([]),
             "meta": {"generated_at": "now", "embedder": "x", "relevant_threshold": .4,
                      "borderline_threshold": .3, "weights": {"relevance": 1.0}}}
    assert report.to_csv_bytes(empty)
    assert report.to_pdf_bytes(empty)[:4] == b"%PDF"


def test_pdf_survives_very_long_unbroken_word(embedder):
    res = pipeline.run_analysis([{"start": 0, "end": 5, "speaker": "A", "text": "jobs " + "x" * 400}],
                                "AI and jobs", embedder)
    res["feedback"]["A"].append({"type": "info", "message": "y" * 500, "evidence": "z" * 500})
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_reports_contain_no_invented_columns(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    cols = set(report.participants_frame(res).columns)
    assert {"speaker", "turns", "words", "speaking_seconds", "time_share_pct", "overall_score"} <= cols


# ------------------------------------------------------------------ storage
def test_storage_errors_are_wrapped(tmp_path):
    bad = tmp_path / "is_a_dir.db"
    bad.mkdir()
    with pytest.raises(storage.StorageError):
        storage.list_sessions(bad)


def test_storage_creates_missing_folder(segments, embedder, tmp_path):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    db = tmp_path / "new" / "folder" / "h.db"
    storage.save_session(res, db)
    assert storage.list_sessions(db)


# ------------------------------------------------------------- transcription
def test_model_load_failure_becomes_friendly_error(monkeypatch):
    import sys, types
    fake = types.ModuleType("faster_whisper")

    class Boom:
        def __init__(self, *a, **k):
            raise OSError("no internet")
    fake.WhisperModel = Boom
    monkeypatch.setitem(sys.modules, "faster_whisper", fake)
    with pytest.raises(tr.TranscriptionError, match="could not be loaded"):
        tr.load_model("tiny")


def test_missing_whisper_package_is_friendly(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    with pytest.raises(tr.TranscriptionError, match="not installed"):
        tr.load_model()


def test_very_short_or_silent_audio_gives_empty_transcript_error():
    class Silent:
        def transcribe(self, path, **kw):
            class I:
                duration = 0.2
            return iter([]), I()
    with pytest.raises(tr.EmptyTranscriptError):
        tr.transcribe_audio("x.wav", model=Silent())


# ------------------------------------------------------- evaluation dataset
def test_eval_dataset_validation(tmp_path):
    good = tmp_path / "g.csv"
    good.write_text("topic,text,human_label\nT,on topic text,1\nT,off topic text,0\n")
    assert len(relevance.load_eval_dataset(good)) == 2
    for name, body in {"cols": "topic,text\nT,x\n", "label": "topic,text,human_label\nT,x,2\nT,y,0\n",
                       "blank": "topic,text,human_label\nT,,1\nT,y,0\n",
                       "one": "topic,text,human_label\nT,x,1\nT,y,1\n"}.items():
        f = tmp_path / f"{name}.csv"
        f.write_text(body)
        with pytest.raises(ValueError):
            relevance.load_eval_dataset(f)


def test_shipped_eval_dataset_is_valid_and_metrics_come_from_labels():
    df = relevance.load_eval_dataset(config.BASE_DIR / "data" / "relevance_eval.csv")
    emb = relevance.BagOfWordsEmbedder()
    sims = []
    for topic, g in df.groupby("topic", sort=False):
        v = emb.encode([topic] + g["text"].tolist())
        sims += [relevance.cosine(v[0], x) for x in v[1:]]
    # same inputs, flipped labels -> metrics must change (proves they are computed, not hard-coded)
    truth = df.human_label.astype(bool).tolist()
    a = relevance.evaluate_threshold(truth, sims, 0.15)
    b = relevance.evaluate_threshold([not t for t in truth], sims, 0.15)
    assert a["f1"] != b["f1"]
