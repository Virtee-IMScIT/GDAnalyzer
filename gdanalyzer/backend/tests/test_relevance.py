import numpy as np
import pytest

from modules import relevance as rel
from modules.speaker_analysis import merge_turns


def test_classify_uses_thresholds_and_min_words():
    assert rel.classify(0.8, 10) == rel.RELEVANT
    assert rel.classify(0.35, 10) == rel.BORDERLINE
    assert rel.classify(0.05, 10) == rel.OFF_TOPIC
    assert rel.classify(0.9, 2) == rel.TOO_SHORT


def test_thresholds_are_configurable():
    assert rel.classify(0.35, 10, relevant=0.3) == rel.RELEVANT


def test_points_mapping_is_clipped():
    assert rel.similarity_to_points(0.0) == 0
    assert rel.similarity_to_points(1.0) == 100
    assert 0 < rel.similarity_to_points(0.4) < 100


def test_on_topic_scores_higher_than_off_topic(embedder):
    turns = merge_turns([
        {"start": 0, "end": 5, "speaker": "A", "text": "AI can automate repetitive jobs but new jobs may emerge"},
        {"start": 5, "end": 9, "speaker": "B", "text": "My favourite sport is cricket and I play weekly"},
    ])
    rows, _ = rel.analyze_relevance("Will AI replace human jobs?", turns, embedder)
    assert rows[0]["similarity"] > rows[1]["similarity"]
    assert rows[1]["label"] == rel.OFF_TOPIC


def test_empty_topic_raises(embedder):
    with pytest.raises(ValueError):
        rel.analyze_relevance("  ", [{"text": "x"}], embedder)


def test_empty_turns_return_empty(embedder):
    rows, _ = rel.analyze_relevance("topic", [], embedder)
    assert rows == []


def test_different_topics_change_scores(embedder):
    turns = merge_turns([{"start": 0, "end": 5, "speaker": "A", "text": "Solar and wind energy reduce carbon emissions"}])
    a, _ = rel.analyze_relevance("Is renewable energy the future?", turns, embedder)
    b, _ = rel.analyze_relevance("Should schools ban mobile phones?", turns, embedder)
    assert a[0]["similarity"] > b[0]["similarity"]


def test_repetition_detection():
    rows = [{"speaker": "A", "index": 0, "words": 8}, {"speaker": "A", "index": 1, "words": 8},
            {"speaker": "B", "index": 2, "words": 8}]
    vecs = np.array([[1.0, 0], [0.99, 0.01], [1.0, 0]])
    found = rel.find_repetitions(rows, vecs, threshold=0.95)
    assert len(found) == 1 and found[0][:3] == ("A", 0, 1)


def test_evaluate_threshold_metrics():
    m = rel.evaluate_threshold([True, True, False, False], [0.9, 0.2, 0.8, 0.1], 0.5)
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["n"] == 4
