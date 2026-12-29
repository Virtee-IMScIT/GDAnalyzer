"""Module 4 - Topic relevance with Sentence Transformers.

Each speaking turn is compared with the discussion topic using cosine similarity of
sentence embeddings. The score is an ESTIMATE of semantic closeness - not a probability
and not a guarantee that the contribution is correct or off-topic.
"""
import logging

import numpy as np

import config

logger = logging.getLogger(__name__)

TOO_SHORT = "Too short to judge"
RELEVANT = "Relevant"
BORDERLINE = "Borderline"
OFF_TOPIC = "Off-topic"


class SentenceTransformerEmbedder:
    """Wraps a Sentence Transformers model. encode(list_of_str) -> array of unit vectors."""

    def __init__(self, model_name=None):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("sentence-transformers is not installed. Run: pip install sentence-transformers") from exc
        self.name = model_name or config.EMBEDDING_MODEL
        try:
            self._model = SentenceTransformer(self.name)
        except Exception as exc:  # download failure, no internet, corrupted cache ...
            logger.exception("Could not load embedding model %s", self.name)
            raise RuntimeError(
                f"The language model '{self.name}' could not be loaded. The first use downloads it (about 90 MB), "
                f"so check your internet connection and try again. ({type(exc).__name__})") from exc

    def encode(self, texts):
        return np.asarray(self._model.encode(list(texts), normalize_embeddings=True))


class BagOfWordsEmbedder:
    """Tiny keyword-overlap embedder. For tests and offline demos ONLY - it is not semantic."""

    name = "bag-of-words (test embedder, not semantic)"

    def encode(self, texts):
        from sklearn.feature_extraction.text import HashingVectorizer
        vec = HashingVectorizer(n_features=2 ** 12, alternate_sign=False, norm="l2", stop_words="english")
        return vec.transform(list(texts)).toarray()


def cosine(a, b):
    """Cosine similarity of two vectors (0 if either is all zeros)."""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def validate_thresholds(relevant=None, borderline=None):
    """Require 0 <= borderline <= relevant <= 1. Returns the effective (relevant, borderline)."""
    relevant = config.RELEVANT_THRESHOLD if relevant is None else relevant
    borderline = config.BORDERLINE_THRESHOLD if borderline is None else borderline
    try:
        ok = 0 <= float(borderline) <= float(relevant) <= 1
    except (TypeError, ValueError):
        ok = False
    if not ok:
        raise ValueError("Invalid relevance thresholds: they must satisfy 0 ≤ borderline ≤ relevant ≤ 1 "
                         f"(got borderline={borderline}, relevant={relevant}).")
    return float(relevant), float(borderline)


def classify(score, words, relevant=None, borderline=None, min_words=None):
    """Turn a similarity score into a label using the configured thresholds."""
    relevant = config.RELEVANT_THRESHOLD if relevant is None else relevant
    borderline = config.BORDERLINE_THRESHOLD if borderline is None else borderline
    min_words = config.MIN_WORDS_TO_JUDGE if min_words is None else min_words
    if words < min_words:
        return TOO_SHORT
    if score >= relevant:
        return RELEVANT
    if score >= borderline:
        return BORDERLINE
    return OFF_TOPIC


def similarity_to_points(score, floor=None, ceil=None):
    """Map similarity to 0-100 points (linear between floor and ceil)."""
    floor = config.RELEVANCE_FLOOR if floor is None else floor
    ceil = config.RELEVANCE_CEIL if ceil is None else ceil
    return float(np.clip((score - floor) / (ceil - floor), 0.0, 1.0) * 100)


def analyze_relevance(topic, turns, embedder, relevant=None, borderline=None):
    """Score every turn against the topic. Returns (rows, vectors).

    rows[i] = {"index", "speaker", "text", "words", "similarity", "points", "label"}
    vectors[i] = embedding of turn i (reused to detect repetition).
    """
    if not topic or not topic.strip():
        raise ValueError("A discussion topic is required to estimate relevance.")
    relevant, borderline = validate_thresholds(relevant, borderline)
    if not turns:
        return [], np.zeros((0, 0))
    vectors = embedder.encode([topic.strip()] + [t["text"] for t in turns])
    topic_vec, turn_vecs = vectors[0], vectors[1:]
    rows = []
    for turn, vec in zip(turns, turn_vecs):
        sim = cosine(topic_vec, vec)
        rows.append({
            "index": turn["index"], "speaker": turn["speaker"], "text": turn["text"],
            "words": turn["words"], "similarity": round(sim, 3),
            "points": round(similarity_to_points(sim), 1),
            "label": classify(sim, turn["words"], relevant, borderline),
        })
    return rows, turn_vecs


def find_repetitions(rows, vectors, threshold=None):
    """Pairs of turns by the SAME speaker that are very similar: [(speaker, i, j, similarity)]."""
    threshold = config.REPETITION_THRESHOLD if threshold is None else threshold
    found = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i]["speaker"] != rows[j]["speaker"]:
                continue
            if rows[i]["words"] < config.MIN_WORDS_TO_JUDGE or rows[j]["words"] < config.MIN_WORDS_TO_JUDGE:
                continue
            sim = cosine(vectors[i], vectors[j])
            if sim >= threshold:
                found.append((rows[i]["speaker"], rows[i]["index"], rows[j]["index"], round(sim, 3)))
    return found


def evaluate_threshold(true_relevant, scores, threshold):
    """Precision/recall/F1/accuracy of 'score >= threshold' vs human labels (True = relevant)."""
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support
    predicted = [s >= threshold for s in scores]
    p, r, f1, _ = precision_recall_fscore_support(true_relevant, predicted, average="binary", zero_division=0)
    return {"threshold": threshold, "precision": float(p), "recall": float(r), "f1": float(f1),
            "accuracy": float(accuracy_score(true_relevant, predicted)), "n": len(scores)}


def load_eval_dataset(path):
    """Load and VALIDATE the labelled relevance dataset (columns: topic, text, human_label in {0,1}).

    Raises ValueError with a clear message for missing columns, blank cells or labels other than 0/1.
    """
    import pandas as pd
    df = pd.read_csv(path)
    missing = {"topic", "text", "human_label"} - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing column(s): {', '.join(sorted(missing))}")
    if df.empty:
        raise ValueError("Dataset has no rows.")
    if df[["topic", "text", "human_label"]].isna().any().any():
        raise ValueError("Dataset has blank cells; every row needs a topic, text and human_label.")
    for col in [c for c in df.columns if c.startswith("annotator_")]:
        if not set(df[col].dropna().unique()) <= {0, 1}:
            raise ValueError(f"{col} must contain only 0 (off-topic), 1 (relevant) or be blank.")
    if not set(df["human_label"].unique()) <= {0, 1}:
        raise ValueError("human_label must be 0 (off-topic) or 1 (relevant).")
    if df["human_label"].nunique() < 2:
        raise ValueError("Dataset needs both relevant (1) and off-topic (0) examples.")
    df["human_label"] = df["human_label"].astype(int)
    return df


def annotator_agreement(df):
    """Agreement between the first two `annotator_*` columns, computed ONLY from the labels present.

    Returns {"annotators", "n", "percent_agreement", "cohen_kappa"} or None when fewer than two annotator
    columns exist or fewer than two rows were labelled by both. Kappa is None if undefined (e.g. no variation).
    """
    from sklearn.metrics import cohen_kappa_score
    cols = [c for c in df.columns if c.startswith("annotator_")][:2]
    if len(cols) < 2:
        return None
    both = df.dropna(subset=cols)
    if len(both) < 2:
        return None
    a, b = both[cols[0]].astype(int), both[cols[1]].astype(int)
    kappa = cohen_kappa_score(a, b) if len(set(a) | set(b)) > 1 else None
    return {"annotators": cols, "n": int(len(both)), "percent_agreement": float((a == b).mean() * 100),
            "cohen_kappa": None if kappa is None or kappa != kappa else float(kappa)}


def load_evaluation_status(path):
    """Read the results file written by scripts/evaluate_relevance.py, or None = 'Not yet evaluated'."""
    import json
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) and "table" in data and "embedder" in data else None
    except (OSError, ValueError):
        return None
