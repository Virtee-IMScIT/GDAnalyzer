"""Content indicators: vocabulary diversity and contribution novelty.

* Vocabulary Diversity Indicator - unique words / total words (type-token ratio) plus repeated-word counts.
  It does NOT measure intelligence or language proficiency, and it falls as speeches get longer.
* Contribution Novelty Indicator - how similar each turn is to EARLIER turns (semantic similarity). A turn that is
  very similar to earlier discussion is a "Potentially repeated contribution"; otherwise "Potentially new
  contribution based on semantic similarity". This is an estimate, never proof that someone generated an idea.
(The reasoning/example-marker "structure" heuristic lives in scoring.py and is kept unchanged.)
"""
import re

import numpy as np

import config

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)

NEW = "Potentially new contribution"
REPEATED = "Potentially repeated contribution"
FIRST = "First contribution"
TOO_SHORT = "Too short to judge"


def tokenize(text):
    """Lower-cased word tokens (Unicode letters, inner apostrophes)."""
    return [w.lower() for w in _WORD.findall(text or "")]


def vocabulary_stats(text):
    """Vocabulary Diversity Indicator for a piece of text.

    Returns total_words, unique_words, type_token_ratio (None below config.MIN_WORDS_FOR_VOCABULARY words),
    repeated_word_count (distinct non-stopwords used >= config.REPEATED_WORD_MIN_COUNT times) and top_repeated.
    """
    words = tokenize(text)
    total, unique = len(words), len(set(words))
    counts = {}
    for w in words:
        if w not in config.STOPWORDS:
            counts[w] = counts.get(w, 0) + 1
    repeated = {w: c for w, c in counts.items() if c >= config.REPEATED_WORD_MIN_COUNT}
    top = sorted(repeated.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    enough = total >= config.MIN_WORDS_FOR_VOCABULARY
    return {"total_words": total, "unique_words": unique,
            "type_token_ratio": (unique / total) if enough else None,
            "repeated_word_count": len(repeated), "top_repeated": top, "enough_words": enough}


def novelty_rows(rows, vectors, threshold=None):
    """Label every turn by its maximum cosine similarity to any EARLIER turn.

    rows: relevance rows (index, speaker, words, label); vectors: matching turn embeddings.
    Returns [{"index", "speaker", "max_similarity", "most_similar_turn", "label"}].
    """
    threshold = config.NOVELTY_SIMILAR_THRESHOLD if threshold is None else threshold
    out = []
    norms = [np.linalg.norm(v) for v in vectors]
    for i, row in enumerate(rows):
        best, best_j = None, None
        for j in range(i):
            if norms[i] == 0 or norms[j] == 0:
                continue
            sim = float(np.dot(vectors[i], vectors[j]) / (norms[i] * norms[j]))
            if best is None or sim > best:
                best, best_j = sim, j
        if row["words"] < config.MIN_WORDS_TO_JUDGE:
            label = TOO_SHORT
        elif i == 0 or best is None:
            label = FIRST
        else:
            label = REPEATED if best >= threshold else NEW
        out.append({"index": row["index"], "speaker": row["speaker"],
                    "max_similarity": None if best is None else round(best, 3),
                    "most_similar_turn": None if best_j is None else rows[best_j]["index"], "label": label})
    return out


def novelty_summary(novelty, speaker):
    """Per-speaker counts and the novelty score (% of judged turns that look new; None if none were judged)."""
    mine = [n for n in novelty if n["speaker"] == speaker]
    new = sum(n["label"] in (NEW, FIRST) for n in mine)
    repeated = sum(n["label"] == REPEATED for n in mine)
    judged = new + repeated
    return {"new": new, "repeated": repeated, "too_short": sum(n["label"] == TOO_SHORT for n in mine),
            "judged": judged, "score": (new / judged * 100) if judged else None}
