"""Module 6 - Transparent, rule-based practice scores (0-100). NOT a trained ML model.

Dimensions (weights in config.SCORE_WEIGHTS):
  relevance      mean of per-turn relevance points (similarity mapped to 0-100)
  participation  closeness of speaking share to a fair share (70%) + enough turns (30%)
  structure      share of turns containing a reasoning/example marker (simple word list)
  initiative     how early the speaker's first turn came
A dimension that cannot be measured (e.g. one speaker only) is left out and the
remaining weights are re-normalised. Clarity is intentionally NOT scored: it cannot
be measured reliably from a transcript alone.
"""
import config
from modules.participation import share_column
from modules.relevance import TOO_SHORT

CORE_DIMENSIONS = ("relevance", "participation", "structure", "initiative")
OPTIONAL_DIMENSIONS = ("speech_quality", "novelty")
DIMENSIONS = CORE_DIMENSIONS + OPTIONAL_DIMENSIONS


def validate_weights(weights=None):
    """Check weights are numeric and non-negative with a positive total; return them NORMALISED to sum to 1.

    Missing dimensions count as 0. Unknown keys, non-numbers, booleans, NaN/inf, negatives or an all-zero
    set raise ValueError with a readable message.
    """
    weights = config.SCORE_WEIGHTS if weights is None else weights
    unknown = set(weights) - set(DIMENSIONS)
    if unknown:
        raise ValueError(f"Unknown score weight(s): {', '.join(sorted(map(str, unknown)))}.")
    clean = {}
    for dim in DIMENSIONS:
        value = weights.get(dim, 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value in (float("inf"), float("-inf")):
            raise ValueError(f"Score weight '{dim}' must be a finite number.")
        if value < 0:
            raise ValueError(f"Score weight '{dim}' must not be negative.")
        clean[dim] = float(value)
    total = sum(clean.values())
    if total <= 0:
        raise ValueError("Score weights must add up to more than zero.")
    return {dim: value / total for dim, value in clean.items()}


def has_structure_marker(text):
    """True if the text contains one of config.STRUCTURE_MARKERS."""
    lowered = text.lower()
    return any(marker in lowered for marker in config.STRUCTURE_MARKERS)


def _relevance_score(rows):
    judged = [r["points"] for r in rows if r["label"] != TOO_SHORT]
    return sum(judged) / len(judged) if judged else None


def _participation_score(row, share_pct, n_speakers):
    if n_speakers < 2 or share_pct is None:
        return None
    fair = 100.0 / n_speakers
    share_score = max(0.0, 1 - abs(share_pct - fair) / fair) * 100
    turn_score = min(row["turns"] / config.MIN_TURNS_TARGET, 1.0) * 100
    return config.PARTICIPATION_SHARE_WEIGHT * share_score + config.PARTICIPATION_TURN_WEIGHT * turn_score


def _structure_score(turns):
    judged = [t for t in turns if t["words"] >= config.MIN_WORDS_TO_JUDGE]
    if not judged:
        return None
    ratio = sum(has_structure_marker(t["text"]) for t in judged) / len(judged)
    return min(ratio / config.STRUCTURE_FULL_MARK_RATIO, 1.0) * 100


def _initiative_score(first_index, n_turns, n_speakers):
    if n_speakers < 2 or n_turns < 2:
        return None
    return (1 - first_index / (n_turns - 1)) * 100


def weighted_overall(scores, weights=None):
    """Weighted mean of the dimensions that are not None. Returns (overall or None, excluded list)."""
    weights = validate_weights(weights)
    used = {d: scores[d] for d in DIMENSIONS if scores.get(d) is not None and weights.get(d, 0) > 0}
    excluded = [d for d in DIMENSIONS if scores.get(d) is None and weights.get(d, 0) > 0]
    total_weight = sum(weights[d] for d in used)
    if not used or total_weight == 0:
        return None, excluded
    return sum(weights[d] * v for d, v in used.items()) / total_weight, excluded


def known_shares(participation_df):
    """Share of talk among LABELLED speakers only, re-normalised to 100%.

    The unlabelled group is a bucket, not a participant, so it is excluded from
    fair-share calculations. Returns ({speaker: share_pct}, share_column_name).
    """
    col = share_column(participation_df)
    if participation_df.empty:
        return {}, col
    known = participation_df[participation_df["speaker"] != config.UNKNOWN_SPEAKER]
    total = known[col].sum()
    if known.empty or not total:
        return {}, col
    return {r["speaker"]: float(r[col]) / float(total) * 100 for _, r in known.iterrows()}, col


def compute_scores(participation_df, relevance_rows, turns, weights=None, extra=None):
    """Return {speaker: {relevance, participation, structure, initiative, overall, excluded}}.

    Participation and initiative need at least 2 labelled speakers and are not computed
    for the unlabelled bucket. `extra` = {speaker: {"speech_quality": x, "novelty": y}} supplies the optional
    dimensions (weight 0 by default, so they do not change the core score unless you enable them in config.py).
    """
    extra = extra or {}
    results = {}
    if participation_df.empty:
        return results
    shares, _ = known_shares(participation_df)
    n_known = len(shares)
    for _, row in participation_df.iterrows():
        speaker = row["speaker"]
        spk_rows = [r for r in relevance_rows if r["speaker"] == speaker]
        spk_turns = [t for t in turns if t["speaker"] == speaker]
        comparable = speaker in shares and n_known >= 2
        scores = {
            "relevance": _relevance_score(spk_rows),
            "participation": _participation_score(row, shares.get(speaker), n_known) if comparable else None,
            "structure": _structure_score(spk_turns),
            "initiative": (_initiative_score(row["first_turn_index"], len(turns), n_known)
                           if comparable else None),
            "speech_quality": extra.get(speaker, {}).get("speech_quality"),
            "novelty": extra.get(speaker, {}).get("novelty"),
        }
        if speaker == config.UNKNOWN_SPEAKER:
            # Unlabelled speech is not a participant: it gets NO participant-level scores (its measurements still
            # appear in the indicator tables and per-turn relevance chart, clearly attributed to "Unlabelled speaker").
            scores = {dim: None for dim in DIMENSIONS}
            overall = None
            excluded = [d for d, w in validate_weights(weights).items() if w > 0]   # none of them is scored
        else:
            overall, excluded = weighted_overall(scores, weights)
        scores = {k: (None if v is None else round(float(v), 1)) for k, v in scores.items()}
        scores["overall"] = None if overall is None else round(float(overall), 1)
        scores["excluded"] = excluded
        results[speaker] = scores
    return results
