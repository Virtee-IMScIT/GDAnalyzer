"""Text Tone Indicator using VADER (a small rule-based English sentiment lexicon; no model download).

Each sentence of a participant's speech is classified Positive / Neutral / Negative from VADER's compound score
(thresholds in config.py). The result is the distribution of sentence tones.

This estimates the emotional TONE OF THE WORDS USED. It does not determine a person's actual emotions,
personality, confidence or state of mind. VADER is built for English, handles sarcasm and domain terms poorly,
and a discussion that debates negative topics will read "negative" without the speaker being negative.
"""
import re

import config

TONE_NOTE = ("Sentiment analysis estimates the emotional tone of the words used; it does not determine a person's "
             "actual emotions or personality.")


class SentimentUnavailable(RuntimeError):
    """The optional sentiment library (vaderSentiment) is not installed."""


_analyzer = None


def is_available():
    """True if vaderSentiment is installed."""
    import importlib.util
    try:
        return importlib.util.find_spec("vaderSentiment") is not None
    except (ImportError, ValueError):
        return False


def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        except ImportError as exc:
            raise SentimentUnavailable("This optional analysis is unavailable because the required dependency "
                                       "(vaderSentiment) is not installed. Run: pip install vaderSentiment") from exc
        _analyzer = SentimentIntensityAnalyzer()
    return _analyzer


def split_sentences(text):
    """Very simple sentence splitter on . ! ? and line breaks (also the Devanagari danda)."""
    parts = re.split(r"(?<=[.!?।])\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p and p.strip()]


def classify_compound(compound):
    """Positive / Neutral / Negative from a VADER compound score."""
    if compound >= config.SENTIMENT_POSITIVE_THRESHOLD:
        return "Positive"
    if compound <= config.SENTIMENT_NEGATIVE_THRESHOLD:
        return "Negative"
    return "Neutral"


def tone_distribution(text):
    """Tone of each sentence -> {"n", "Positive", "Neutral", "Negative"} (percentages; None when nothing to judge).

    Raises SentimentUnavailable if vaderSentiment is missing.
    """
    analyzer = _get_analyzer()
    counts = {"Positive": 0, "Neutral": 0, "Negative": 0}
    for sentence in split_sentences(text):
        if len(re.findall(r"\w+", sentence)) < config.SENTIMENT_MIN_WORDS:
            continue
        counts[classify_compound(analyzer.polarity_scores(sentence)["compound"])] += 1
    n = sum(counts.values())
    if not n:
        return {"n": 0, "Positive": None, "Neutral": None, "Negative": None}
    return {"n": n, **{k: v / n * 100 for k, v in counts.items()}}


def tone_for_speakers(turns):
    """{speaker: tone_distribution} over all of each speaker's turns."""
    by_speaker = {}
    for t in turns:
        by_speaker.setdefault(t["speaker"], []).append(t["text"])
    return {spk: tone_distribution(" ".join(texts)) for spk, texts in by_speaker.items()}
