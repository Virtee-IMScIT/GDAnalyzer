"""Speech quality indicators from the transcript and its timestamps.

Everything here is a simple, transparent measurement:
  * pace            words per minute (WPM) over the speaker's transcript-segment time
  * fillers         configurable filler words, counted per 100 words
  * pauses          silent gaps inside one speaker's speech (needs MEASURED timestamps from audio)
  * fluency         "Speech Fluency Indicator" 0-100 built from the three above (formula in config.py)
  * time slot       actual speaking time vs an allotted slot ("Time Utilization Indicator")

Limits, stated plainly: Whisper often leaves out "um/uh", so filler counts from audio transcripts under-count.
Pause analysis is only done when timestamps came from audio transcription; timestamps typed or pasted by a person
are estimates and never used for pauses. None of this measures intelligence, confidence or language ability.
"""
import re

import numpy as np

import config
from modules import speaker_analysis

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)


def count_words(text):
    """Number of word tokens (letters, with inner apostrophes); numbers and symbols are ignored."""
    return len(_WORD.findall(text or ""))


# ------------------------------------------------------------------ pace
def words_per_minute(words, seconds):
    """WPM = words / (seconds / 60). Returns None for zero, negative or missing durations."""
    try:
        if seconds is None or seconds != seconds or float(seconds) <= 0 or words is None:
            return None
    except (TypeError, ValueError):
        return None
    return float(words) / (float(seconds) / 60.0)


def describe_pace(wpm, wpm_range=None):
    """Descriptive position against the configured range - a description, not a quality judgement."""
    if wpm is None:
        return "unavailable"
    low, high = wpm_range or config.WPM_RANGE
    if wpm < low:
        return "below the configured range"
    if wpm > high:
        return "above the configured range"
    return "within the configured range"


# --------------------------------------------------------------- fillers
def _tokens(text):
    return (text or "").lower().split()


def _strip(token):
    return re.sub(r"[^\w']+", "", token, flags=re.UNICODE)


def _set_off(tokens, i, length):
    """True if tokens[i:i+length] is set off by punctuation (comma/sentence boundary) on either side."""
    after = tokens[i + length - 1]
    before = tokens[i - 1] if i > 0 else ""
    return bool(re.search(r"[,;.!?—-]$", after)) or bool(re.search(r"[,;.!?—-]$", before))


def find_fillers(text, always=None, context=None, mode=None):
    """Return a list of filler words/phrases found in `text`.

    Strategy (documented limitation: a heuristic, will miss and over-count some uses):
      * "always" fillers (um, uh, ...) are counted wherever they appear as a whole word;
      * "context" items (like, actually, basically, you know) are ordinary words, so by default they are counted
        only when set off by commas / sentence boundaries ("..., like, ..."); mode "all" counts every
        occurrence, mode "never" counts none.
    """
    always = {w.lower() for w in (config.FILLER_WORDS_ALWAYS if always is None else always)}
    context = [c.lower().split() for c in (config.FILLER_WORDS_CONTEXT if context is None else context)]
    mode = config.FILLER_CONTEXT_MODE if mode is None else mode
    tokens = _tokens(text)
    clean = [_strip(t) for t in tokens]
    found, i = [], 0
    while i < len(tokens):
        if clean[i] in always:
            found.append(clean[i])
            i += 1
            continue
        hit = None
        for phrase in sorted(context, key=len, reverse=True):          # longest phrase first
            n = len(phrase)
            if clean[i:i + n] == phrase:
                hit = phrase
                break
        if hit and mode != "never":
            n = len(hit)
            if mode == "all" or _set_off(tokens, i, n):
                found.append(" ".join(hit))
                i += n
                continue
        i += 1
    return found


def filler_stats(text, words=None):
    """{"count", "per_100_words", "found": Counter-like dict} or per_100 None when there are no words."""
    words = count_words(text) if words is None else words
    found = find_fillers(text)
    counts = {}
    for f in found:
        counts[f] = counts.get(f, 0) + 1
    return {"count": len(found), "per_100_words": (len(found) / words * 100) if words else None, "found": counts}


# ---------------------------------------------------------------- pauses
def pause_stats(segments, speaker, threshold=None):
    """Pauses inside `speaker`'s speech: gaps >= threshold between consecutive segments of that speaker with
    nobody else speaking in between. Needs MEASURED timestamps; otherwise returns available=False (never invented).
    """
    threshold = config.PAUSE_THRESHOLD_SECONDS if threshold is None else threshold
    segs = speaker_analysis.clean_segments(segments)
    mine = [s for s in segs if s["speaker"] == speaker]
    if not mine or not all(s["timing"] == "measured" for s in mine):
        return {"available": False, "reason": "Pause analysis unavailable: it needs timestamps measured from audio "
                                              "transcription (not typed or pasted timestamps)."}
    gaps = []
    ordered = [s for s in segs if s["timing"] == "measured"]
    for a, b in zip(ordered, ordered[1:]):
        if a["speaker"] == speaker and b["speaker"] == speaker:
            gap = b["start"] - a["end"]
            if gap >= threshold:
                gaps.append(gap)
    return {"available": True, "count": len(gaps), "total_seconds": float(sum(gaps)),
            "average_seconds": float(np.mean(gaps)) if gaps else 0.0,
            "longest_seconds": float(max(gaps)) if gaps else 0.0,
            "long_count": sum(g >= config.LONG_PAUSE_SECONDS for g in gaps), "threshold": threshold}


# --------------------------------------------------------------- fluency
def fluency_indicator(words, filler_per_100, pauses, speaking_seconds):
    """Speech Fluency Indicator (0-100). Returns {"score", "components", "note"}; score None if too little speech.

    components: penalty (0-1) for each measurable feature. score = 100 * sum(w*(1-penalty)) / sum(w) over the
    components that could be measured (weights: config.FLUENCY_WEIGHTS).
    """
    if words is None or words < config.MIN_WORDS_FOR_SPEECH_STATS:
        return {"score": None, "components": {}, "note": f"Not enough speech (fewer than "
                                                         f"{config.MIN_WORDS_FOR_SPEECH_STATS} words)."}
    penalties = {}
    if filler_per_100 is not None:
        penalties["filler"] = min(filler_per_100 / config.FLUENCY_FILLER_RATE_FULL_PENALTY, 1.0)
    if pauses and pauses.get("available") and speaking_seconds:
        ratio = pauses["total_seconds"] / (speaking_seconds + pauses["total_seconds"])
        penalties["pause_ratio"] = min(ratio / config.FLUENCY_PAUSE_RATIO_FULL_PENALTY, 1.0)
        penalties["long_pauses"] = min(pauses["long_count"] / config.FLUENCY_LONG_PAUSES_FULL_PENALTY, 1.0)
    weights = {k: config.FLUENCY_WEIGHTS[k] for k in penalties}
    total = sum(weights.values())
    if not total:
        return {"score": None, "components": penalties, "note": "No measurable fluency components."}
    score = 100 * sum(weights[k] * (1 - penalties[k]) for k in penalties) / total
    missing = [k for k in config.FLUENCY_WEIGHTS if k not in penalties]
    note = "" if not missing else "Computed without: " + ", ".join(missing) + " (not measurable for this input)."
    return {"score": round(float(score), 1), "components": {k: round(v, 3) for k, v in penalties.items()},
            "note": note}


# ------------------------------------------------------------- time slot
def time_utilization(speaking_seconds, slot_seconds=None, fixed_slots=False):
    """Allocated vs actual speaking time.

    Labelled "Time Utilization Indicator" unless the discussion really used fixed slots (fixed_slots=True), in which
    case it is the "Speaking-slot utilization". Returns available=False when speaking time is unknown.
    """
    slot = config.DEFAULT_SLOT_SECONDS if slot_seconds is None else slot_seconds
    label = "Speaking-slot utilization" if fixed_slots else "Time Utilization Indicator"
    if speaking_seconds is None or speaking_seconds != speaking_seconds or slot is None or slot <= 0:
        return {"available": False, "label": label, "allocated_seconds": slot}
    used = float(speaking_seconds)
    return {"available": True, "label": label, "allocated_seconds": float(slot), "used_seconds": used,
            "utilization_pct": used / slot * 100, "remaining_seconds": float(slot) - used,
            "over_slot": used > slot}


# --------------------------------------------------------------- per speaker
def speaker_speech_stats(segments, turns, speaker, slot_seconds=None, fixed_slots=False):
    """All speech-quality indicators for one speaker."""
    mine = [t for t in turns if t["speaker"] == speaker]
    text = " ".join(t["text"] for t in mine)
    words = count_words(text)
    timed = [t for t in mine if t["duration"] is not None]
    seconds = sum(t["duration"] for t in timed) if timed and len(timed) == len(mine) else None
    timing = ("none" if seconds is None else
              "measured" if all(t.get("timing") == "measured" for t in mine) else "estimated")
    wpm = words_per_minute(words, seconds) if words >= config.MIN_WORDS_FOR_SPEECH_STATS else None
    fillers = filler_stats(text, words)
    pauses = pause_stats(segments, speaker)
    fluency = fluency_indicator(words, fillers["per_100_words"], pauses, seconds)
    return {"words": words, "speaking_seconds": seconds, "timing_basis": timing, "wpm": wpm,
            "pace": describe_pace(wpm), "fillers": fillers, "pauses": pauses, "fluency": fluency,
            "time": time_utilization(seconds, slot_seconds, fixed_slots)}
