"""Speech quality, content analysis, sentiment, time slot, optional score dimensions and feature status."""
import pytest

import config
from modules import content_analysis as ca
from modules import features, pipeline, scoring, sentiment
from modules import speaker_analysis as sa
from modules import speech_quality as sq


def seg(start, end, speaker, text, timing="measured"):
    return {"start": start, "end": end, "speaker": speaker, "text": text, "timing": timing}


# ------------------------------------------------------------------- pace
def test_wpm_formula():
    assert sq.words_per_minute(150, 60) == 150
    assert sq.words_per_minute(60, 30) == 120


@pytest.mark.parametrize("seconds", [0, -5, None, float("nan"), "abc"])
def test_wpm_safe_for_bad_duration(seconds):
    assert sq.words_per_minute(100, seconds) is None


def test_pace_description_uses_configurable_range_not_good_bad():
    assert sq.describe_pace(80, (100, 160)) == "below the configured range"
    assert sq.describe_pace(130, (100, 160)) == "within the configured range"
    assert sq.describe_pace(200, (100, 160)) == "above the configured range"
    assert sq.describe_pace(None) == "unavailable"
    assert sq.describe_pace(80, (50, 90)) == "within the configured range"          # range really is configurable


def test_count_words_ignores_numbers_and_symbols_and_handles_unicode():
    assert sq.count_words("AI will change 100 jobs!") == 4
    assert sq.count_words("") == 0 and sq.count_words(None) == 0
    assert sq.count_words("नमस्ते दोस्तों") >= 1


# ----------------------------------------------------------------- fillers
def test_always_fillers_counted_everywhere():
    assert sq.find_fillers("Um I think uh that umm it is fine") == ["um", "uh", "umm"]


def test_context_fillers_only_when_set_off_by_default():
    assert sq.find_fillers("I like pizza and I would like to eat it") == []                 # ordinary verb uses
    assert sq.find_fillers("It was, like, really big") == ["like"]
    assert sq.find_fillers("Actually, we agree") == ["actually"]
    assert sq.find_fillers("We actually agree on that") == []
    assert sq.find_fillers("Well, you know, it works") == ["you know"]
    assert sq.find_fillers("I know you like it") == []


def test_context_mode_all_and_never():
    text = "I like pizza and you know it"
    assert sq.find_fillers(text, mode="all") == ["like", "you know"]
    assert sq.find_fillers(text + " um", mode="never") == ["um"]


def test_filler_word_list_is_configurable():
    assert sq.find_fillers("so yeah right", always=["yeah"], context=[]) == ["yeah"]


def test_filler_stats_rate_per_100_words():
    text = "um " + "word " * 99
    st = sq.filler_stats(text)
    assert st["count"] == 1 and st["per_100_words"] == pytest.approx(1.0, abs=0.02)
    assert sq.filler_stats("")["per_100_words"] is None


# ------------------------------------------------------------------ pauses
def test_pauses_from_measured_timestamps():
    segs = [seg(0, 5, "A", "one"), seg(7, 10, "A", "two"),               # 2.0 s pause
            seg(10.2, 12, "A", "three"),                                  # 0.2 s gap (below threshold)
            seg(16, 18, "A", "four")]                                     # 4.0 s long pause
    p = sq.pause_stats(segs, "A")
    assert p["available"] and p["count"] == 2
    assert p["total_seconds"] == pytest.approx(6.0) and p["longest_seconds"] == pytest.approx(4.0)
    assert p["average_seconds"] == pytest.approx(3.0) and p["long_count"] == 1


def test_gap_across_another_speaker_is_not_a_pause():
    segs = [seg(0, 5, "A", "x"), seg(5, 8, "B", "y"), seg(12, 15, "A", "z")]
    assert sq.pause_stats(segs, "A")["count"] == 0


def test_pause_threshold_is_configurable():
    segs = [seg(0, 5, "A", "one"), seg(5.5, 8, "A", "two")]
    assert sq.pause_stats(segs, "A")["count"] == 0
    assert sq.pause_stats(segs, "A", threshold=0.4)["count"] == 1


def test_pauses_unavailable_without_measured_timestamps_and_never_invented():
    est = [seg(0, 5, "A", "one", "estimated"), seg(9, 12, "A", "two", "estimated")]
    none = [seg(None, None, "A", "one", "none")]
    for segs in (est, none):
        p = sq.pause_stats(segs, "A")
        assert p["available"] is False and "unavailable" in p["reason"].lower()
        assert "count" not in p


# ---------------------------------------------------------------- fluency
def test_fluency_requires_enough_words():
    assert sq.fluency_indicator(5, 0.0, None, 10)["score"] is None


def test_fluency_formula_and_missing_components():
    # no fillers, no pauses measured -> only the filler component -> 100
    assert sq.fluency_indicator(100, 0.0, None, 60)["score"] == 100.0
    full = sq.fluency_indicator(100, config.FLUENCY_FILLER_RATE_FULL_PENALTY, None, 60)
    assert full["score"] == 0.0 and "pause_ratio" in full["note"]
    pauses = {"available": True, "total_seconds": 0.0, "long_count": 0}
    assert sq.fluency_indicator(100, 0.0, pauses, 60)["score"] == 100.0
    bad = {"available": True, "total_seconds": 60.0, "long_count": 3}
    s = sq.fluency_indicator(100, 0.0, bad, 60)["score"]
    assert s == pytest.approx(50.0)          # filler fine (0.5 weight), pauses/long fully penalised


def test_fluency_is_deterministic():
    a = sq.fluency_indicator(80, 3.0, {"available": True, "total_seconds": 5, "long_count": 1}, 50)
    assert a == sq.fluency_indicator(80, 3.0, {"available": True, "total_seconds": 5, "long_count": 1}, 50)


# -------------------------------------------------------------- time slot
def test_time_utilization_example_from_spec():
    t = sq.time_utilization(100, 120)
    assert t["allocated_seconds"] == 120 and t["used_seconds"] == 100
    assert t["utilization_pct"] == pytest.approx(83.3, abs=0.05) and t["remaining_seconds"] == 20


def test_time_utilization_labels_and_overrun_and_missing():
    assert sq.time_utilization(60, 120)["label"] == "Time Utilization Indicator"
    assert sq.time_utilization(60, 120, fixed_slots=True)["label"] == "Speaking-slot utilization"
    assert sq.time_utilization(150, 120)["over_slot"] is True
    assert sq.time_utilization(None, 120)["available"] is False
    assert sq.time_utilization(60, 0)["available"] is False
    assert sq.time_utilization(60)["allocated_seconds"] == config.DEFAULT_SLOT_SECONDS == 120


def test_speaker_stats_end_to_end_with_measured_audio_timing():
    segs = [seg(0, 20, "A", "Um, I think we should, like, plan this carefully because the risks are real and large"),
            seg(24, 40, "A", "However the benefits are also large so we should proceed with a clear plan"),
            seg(40, 50, "B", "I agree with that")]
    turns = sa.merge_turns(segs)
    st = sq.speaker_speech_stats(segs, turns, "A", slot_seconds=120)
    assert st["timing_basis"] == "measured" and st["pauses"]["available"]
    assert st["fillers"]["count"] == 2 and st["wpm"] is not None
    assert st["time"]["used_seconds"] == pytest.approx(36.0)        # turn spans 0-20 and 24-40 are separate turns


def test_empty_and_missing_timestamps_in_speaker_stats():
    segs = [{"start": None, "end": None, "speaker": "A", "text": "no timing here at all just words " * 5}]
    turns = sa.merge_turns(segs)
    st = sq.speaker_speech_stats(segs, turns, "A")
    assert st["wpm"] is None and st["timing_basis"] == "none" and not st["time"]["available"]
    assert not st["pauses"]["available"]
    empty = sq.speaker_speech_stats([], [], "A")
    assert empty["words"] == 0 and empty["wpm"] is None and empty["fluency"]["score"] is None


# ------------------------------------------------------------ vocabulary
def test_vocabulary_diversity_and_repeats():
    text = "jobs will change " * 12 + "unique ideas matter"
    v = ca.vocabulary_stats(text)
    assert v["total_words"] == 39 and v["unique_words"] == 6
    assert v["type_token_ratio"] == pytest.approx(6 / 39)
    assert ("jobs", 12) in v["top_repeated"] and v["repeated_word_count"] == 2     # jobs, change ("will" is a stopword)
    assert "will" not in dict(v["top_repeated"])


def test_vocabulary_short_and_empty_text():
    assert ca.vocabulary_stats("too short")["type_token_ratio"] is None
    e = ca.vocabulary_stats("")
    assert e["total_words"] == 0 and e["type_token_ratio"] is None and e["repeated_word_count"] == 0
    assert ca.vocabulary_stats(None)["total_words"] == 0


# ---------------------------------------------------------------- novelty
def _row(i, spk, words=8):
    return {"index": i, "speaker": spk, "words": words}


def test_novelty_labels_from_similarity():
    import numpy as np
    rows = [_row(0, "A"), _row(1, "B"), _row(2, "A"), _row(3, "B", words=2)]
    vecs = np.array([[1.0, 0, 0], [0.99, 0.05, 0], [0, 1.0, 0], [1.0, 0, 0]])
    out = ca.novelty_rows(rows, vecs)
    assert [o["label"] for o in out] == [ca.FIRST, ca.REPEATED, ca.NEW, ca.TOO_SHORT]
    assert out[1]["most_similar_turn"] == 0 and out[1]["max_similarity"] > 0.95


def test_novelty_threshold_is_configurable_and_summary():
    import numpy as np
    rows = [_row(0, "A"), _row(1, "B")]
    vecs = np.array([[1.0, 0], [0.8, 0.6]])        # cosine 0.8
    assert ca.novelty_rows(rows, vecs, threshold=0.9)[1]["label"] == ca.NEW
    assert ca.novelty_rows(rows, vecs, threshold=0.7)[1]["label"] == ca.REPEATED
    summ = ca.novelty_summary(ca.novelty_rows(rows, vecs, threshold=0.7), "B")
    assert summ["repeated"] == 1 and summ["score"] == 0.0
    assert ca.novelty_summary([], "A")["score"] is None


def test_novelty_wording_is_cautious():
    assert "Potentially" in ca.NEW and "Potentially" in ca.REPEATED
    assert "new idea" not in (ca.NEW + ca.REPEATED).lower()


# -------------------------------------------------------------- sentiment
def test_sentiment_distribution_sums_to_100():
    d = sentiment.tone_distribution("I love this plan. This is a terrible mistake. We meet at ten tomorrow.")
    assert d["n"] == 3 and d["Positive"] + d["Neutral"] + d["Negative"] == pytest.approx(100)
    assert d["Positive"] > 0 and d["Negative"] > 0


def test_sentiment_empty_text_and_short_sentences():
    for text in ("", "   ", None, "Ok. Yes. No."):
        d = sentiment.tone_distribution(text)
        assert d["n"] == 0 and d["Positive"] is None


def test_sentiment_multiple_speakers():
    turns = [{"speaker": "A", "text": "This is a wonderful idea and I love it."},
             {"speaker": "B", "text": "That is an awful plan and I hate it."}]
    out = sentiment.tone_for_speakers(turns)
    assert out["A"]["Positive"] == 100 and out["B"]["Negative"] == 100


def test_sentiment_thresholds_configurable(monkeypatch):
    monkeypatch.setattr(config, "SENTIMENT_POSITIVE_THRESHOLD", 0.99)
    assert sentiment.classify_compound(0.5) == "Neutral"


def test_missing_sentiment_library_is_reported_not_crashing(monkeypatch, segments, embedder):
    import sys
    monkeypatch.setitem(sys.modules, "vaderSentiment", None)
    monkeypatch.setitem(sys.modules, "vaderSentiment.vaderSentiment", None)
    monkeypatch.setattr(sentiment, "_analyzer", None)
    assert sentiment.is_available() is False
    with pytest.raises(sentiment.SentimentUnavailable, match="not installed"):
        sentiment.tone_distribution("I like this plan very much")
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)       # pipeline must still work
    assert res["tone_error"] and all(i["tone"] is None for i in res["indicators"].values())
    assert any("vaderSentiment" in w for w in res["warnings"])


def test_tone_wording_has_no_psychological_labels():
    banned = ("aggressive", "nervous", "stressed", "confident", "anxious")
    assert not any(b in sentiment.TONE_NOTE.lower() for b in banned)
    assert "does not determine a person's actual emotions" in sentiment.TONE_NOTE


# ----------------------------------------------- optional score dimensions
def test_default_core_score_unchanged_by_new_indicators(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    assert config.SCORE_WEIGHTS["speech_quality"] == 0 and config.SCORE_WEIGHTS["novelty"] == 0
    for spk, sc in res["scores"].items():
        core = {k: sc[k] for k in scoring.CORE_DIMENSIONS}
        overall, _ = scoring.weighted_overall(core, {k: config.SCORE_WEIGHTS[k] for k in scoring.CORE_DIMENSIONS})
        assert sc["overall"] == pytest.approx(overall, abs=0.06)


def test_enabling_optional_weights_changes_score_and_is_deterministic(embedder):
    segs = [seg(0, 20, "A", "Um, I think, like, this matters because jobs will change quickly in the future"),
            seg(20, 40, "B", "AI will change jobs because automation grows however new jobs will appear")]
    base = pipeline.run_analysis(segs, "AI and jobs", embedder)
    w = dict(config.SCORE_WEIGHTS, speech_quality=0.3, novelty=0.2)
    on1 = pipeline.run_analysis(segs, "AI and jobs", embedder, weights=w)
    on2 = pipeline.run_analysis(segs, "AI and jobs", embedder, weights=w)
    assert on1["scores"] == on2["scores"]
    assert on1["scores"]["A"]["overall"] != base["scores"]["A"]["overall"]
    assert sum(on1["meta"]["weights"].values()) == pytest.approx(1.0)


def test_unavailable_optional_dimension_is_dropped_and_listed_only_if_weighted():
    scores = {"relevance": 80, "participation": 60, "structure": 40, "initiative": 20,
              "speech_quality": None, "novelty": None}
    o1, ex1 = scoring.weighted_overall(scores, {"relevance": 1, "participation": 1, "structure": 1, "initiative": 1})
    assert ex1 == [] and o1 == pytest.approx(50)
    _, ex2 = scoring.weighted_overall(scores, {"relevance": 1, "speech_quality": 1})
    assert ex2 == ["speech_quality"] or "speech_quality" in ex2


def test_validate_weights_accepts_new_dimensions():
    w = scoring.validate_weights({"relevance": 1, "speech_quality": 1})
    assert w["speech_quality"] == pytest.approx(0.5)


# -------------------------------------------------- pipeline integration
def test_pipeline_exposes_all_indicator_groups(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, slot_seconds=60, expected_participants=3)
    ind = res["indicators"]["Asha"]
    assert set(ind) == {"speech", "vocabulary", "novelty", "tone"}
    assert ind["speech"]["time"]["allocated_seconds"] == 60
    assert res["settings"]["slot_seconds"] == 60 and res["visual"] is None


def test_expected_participants_mismatch_warns(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, expected_participants=2)
    assert any("expected" in w for w in res["warnings"])


def test_unlabelled_bucket_gets_no_time_slot(embedder):
    res = pipeline.run_analysis([seg(0, 30, "", "Some words here that nobody labelled at all really")],
                                "topic words", embedder, slot_seconds=120)
    assert res["indicators"]["Unlabelled speaker"]["speech"]["time"]["available"] is False


def test_prepared_transcript_timing_is_estimated_and_pauses_unavailable(embedder):
    segs = sa.parse_labelled_transcript("[00:00] A: First point about jobs and AI today\n[00:20] B: Second point about AI")
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    sp = res["indicators"]["A"]["speech"]
    assert sp["timing_basis"] == "estimated" and sp["pauses"]["available"] is False


# ------------------------------------------------------------- features
def test_feature_status_has_three_states_and_never_raises():
    rows = features.feature_status()
    assert {r[1] for r in rows} <= {features.AVAILABLE, features.OPTIONAL, features.NOT_AVAILABLE}
    names = " ".join(r[0] for r in rows)
    for needle in ("Transcript", "diarization", "OpenCV", "MediaPipe", "DeepFace", "tone"):
        assert needle in names


def test_feature_status_reports_missing_dependencies(monkeypatch):
    monkeypatch.setattr(features, "_has", lambda name: False)
    monkeypatch.setattr(features.visual_analysis, "availability",
                        lambda: {"opencv": False, "mediapipe": False, "deepface": False,
                                 "hand_model": False, "pose_model": False})
    d = {r[0]: r for r in features.feature_status()}
    assert d["Speaker diarization (pyannote)"][1] == features.OPTIONAL
    assert d["Speech-to-text (Faster-Whisper)"][1] == features.NOT_AVAILABLE
    assert "opencv" in d["Video: face visibility, camera-facing, head movement (OpenCV)"][2].lower()
