import pytest

from modules import participation, relevance, scoring
from modules.speaker_analysis import merge_turns


def test_weighted_overall_renormalises_missing_dimensions():
    scores = {"relevance": 80, "participation": None, "structure": 40, "initiative": None}
    overall, excluded = scoring.weighted_overall(scores, {"relevance": 0.5, "participation": 0.3,
                                                          "structure": 0.5, "initiative": 0.1})
    assert overall == pytest.approx(60.0)
    assert set(excluded) == {"participation", "initiative"}


def test_weights_change_result():
    scores = {"relevance": 100, "participation": 0, "structure": 0, "initiative": 0}
    a, _ = scoring.weighted_overall(scores, {"relevance": 1, "participation": 1, "structure": 1, "initiative": 1})
    b, _ = scoring.weighted_overall(scores, {"relevance": 3, "participation": 1, "structure": 1, "initiative": 1})
    assert b > a


def test_all_missing_returns_none():
    overall, _ = scoring.weighted_overall({d: None for d in scoring.DIMENSIONS})
    assert overall is None


def test_structure_marker_detection():
    assert scoring.has_structure_marker("For example, solar power is growing")
    assert not scoring.has_structure_marker("I like it")


def test_full_scoring(segments, embedder):
    turns = merge_turns(segments)
    rows, _ = relevance.analyze_relevance("Will AI replace human jobs?", turns, embedder)
    part = participation.compute_participation(turns)
    scores = scoring.compute_scores(part, rows, turns)
    assert set(scores) == {"Asha", "Ben", "Chen"}
    for s in scores.values():
        assert s["overall"] is None or 0 <= s["overall"] <= 100
    assert scores["Asha"]["structure"] == 100       # both Asha turns contain markers
    assert scores["Asha"]["initiative"] == 100      # spoke first
    assert scores["Chen"]["relevance"] is None      # only 2 words: too short to judge


def test_single_speaker_has_no_participation_score(embedder):
    segs = [{"start": None, "end": None, "speaker": "Unlabelled speaker",
             "text": "AI will change jobs because automation grows quickly"}]
    turns = merge_turns(segs)
    rows, _ = relevance.analyze_relevance("AI and jobs", turns, embedder)
    s = scoring.compute_scores(participation.compute_participation(turns), rows, turns)["Unlabelled speaker"]
    assert s["participation"] is None and s["initiative"] is None
    assert "participation" in s["excluded"]
