"""Module 3 - Speaker handling.

Honest by design: Whisper does NOT know who is speaking. Speakers come from
  (a) a prepared transcript such as "Alice: I think ...",
  (b) manual labelling in the app, or
  (c) optional pyannote.audio diarization (anonymous labels like "Speaker 1").
Anything unlabelled stays UNKNOWN_SPEAKER - we never guess identities.
"""
import logging
import math
import re

import config

logger = logging.getLogger(__name__)

_LINE = re.compile(r"^\s*(?:\[(\d{1,2}):(\d{2})(?::(\d{2}))?\]\s*)?([^:\[\]\n]{1,40}):\s*(.+)$")
_STAMP_ONLY = re.compile(r"^\s*\[(\d{1,2}):(\d{2})(?::(\d{2}))?\]\s*(.+)$")


def _seconds(a, b, c):
    """[mm:ss] or [hh:mm:ss] -> seconds."""
    if c is None:
        return int(a) * 60 + int(b)
    return int(a) * 3600 + int(b) * 60 + int(c)


def _looks_like_name(label):
    """A speaker label is short (max 4 words) and has no sentence punctuation."""
    label = label.strip()
    return bool(label) and len(label.split()) <= 4 and not re.search(r"[.,;!?]", label)


def parse_labelled_transcript(text):
    """Parse lines like '[00:12] Alice: text' or 'Alice: text' into segments.

    Lines without 'Name:' continue the previous speaker's text. If every line has a
    timestamp, durations are derived from the next line's start; the last line's end
    is estimated from its word count (config.SPEAKING_RATE_WPS).
    """
    segments = []
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        m = _LINE.match(line)
        if m and _looks_like_name(m.group(4)):
            start = _seconds(m.group(1), m.group(2), m.group(3)) if m.group(1) else None
            segments.append({"start": start, "end": None, "text": m.group(5).strip(),
                             "speaker": m.group(4).strip(), "timing": "estimated"})
            continue
        s = _STAMP_ONLY.match(line)
        if s:
            segments.append({"start": _seconds(s.group(1), s.group(2), s.group(3)), "end": None,
                             "text": s.group(4).strip(), "speaker": config.UNKNOWN_SPEAKER, "timing": "estimated"})
        elif segments:
            segments[-1]["text"] += " " + line.strip()
        else:
            segments.append({"start": None, "end": None, "text": line.strip(),
                             "speaker": config.UNKNOWN_SPEAKER})

    if segments and all(s["start"] is not None for s in segments):
        for i, seg in enumerate(segments):
            if i + 1 < len(segments):
                seg["end"] = segments[i + 1]["start"]
            else:
                seg["end"] = seg["start"] + len(seg["text"].split()) / config.SPEAKING_RATE_WPS
    else:  # partial or no timestamps -> no durations (we will not invent them)
        for seg in segments:
            seg["start"], seg["end"] = None, None
    return segments


def run_pyannote_diarization(audio_path, hf_token):
    """OPTIONAL. Return [(start, end, 'Speaker 1'), ...]. Needs pyannote.audio + a Hugging Face token."""
    try:
        from pyannote.audio import Pipeline
    except ImportError as exc:
        raise RuntimeError("pyannote.audio is not installed. See the README 'Optional diarization' section.") from exc
    name = "pyannote/speaker-diarization-3.1"
    try:
        try:
            pipeline = Pipeline.from_pretrained(name, token=hf_token)
        except TypeError:  # older pyannote versions
            pipeline = Pipeline.from_pretrained(name, use_auth_token=hf_token)
        output = pipeline(audio_path)
    except Exception as exc:
        logger.exception("pyannote diarization failed")
        raise RuntimeError(f"Diarization failed: {exc}") from exc
    annotation = getattr(output, "speaker_diarization", output)
    names, turns = {}, []
    for turn, _, label in annotation.itertracks(yield_label=True):
        names.setdefault(label, f"Speaker {len(names) + 1}")
        turns.append((float(turn.start), float(turn.end), names[label]))
    return turns


def assign_speakers_from_diarization(segments, diarization_turns):
    """Give each transcript segment the diarization speaker with the largest time overlap."""
    result = []
    for seg in segments:
        if seg.get("start") is None or seg.get("end") is None:
            result.append({**seg, "speaker": config.UNKNOWN_SPEAKER})
            continue
        overlap = {}
        for start, end, label in diarization_turns:
            amount = min(seg["end"], end) - max(seg["start"], start)
            if amount > 0:
                overlap[label] = overlap.get(label, 0) + amount
        speaker = max(overlap, key=overlap.get) if overlap else config.UNKNOWN_SPEAKER
        result.append({**seg, "speaker": speaker})
    return result


def has_known_speakers(segments):
    """True if at least one segment has a real speaker label."""
    return any(s["speaker"] != config.UNKNOWN_SPEAKER for s in clean_segments(segments))


def _text(value):
    """Cell value -> clean string. None / NaN become '' (never the text 'nan')."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    return str(value).strip()


def _time(value):
    """Cell value -> finite non-negative float seconds, or None if missing/invalid."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number) or number < 0:
        return None
    return number


def clean_segments(segments):
    """Drop malformed/empty rows, blank speakers -> UNKNOWN_SPEAKER, invalid times -> None.

    Accepts anything list-like; rows that are not dicts or have no text are skipped.
    """
    cleaned = []
    for s in segments or []:
        if not isinstance(s, dict):
            continue
        text = _text(s.get("text"))
        if not text:
            continue
        start, end = _time(s.get("start")), _time(s.get("end"))
        timing = _text(s.get("timing")).lower()
        if start is None or end is None:
            timing = "none"
        elif timing != "measured":
            timing = "estimated"      # anything not explicitly measured from audio is treated as an estimate
        cleaned.append({"start": start, "end": end, "text": text, "timing": timing,
                        "speaker": _text(s.get("speaker")) or config.UNKNOWN_SPEAKER})
    return cleaned


def merge_turns(segments, max_gap=None):
    """Merge consecutive segments of the same speaker into speaking turns."""
    max_gap = config.MERGE_GAP_SECONDS if max_gap is None else max_gap
    turns = []
    for seg in clean_segments(segments):
        prev = turns[-1] if turns else None
        close = True
        if prev is not None and prev["end"] is not None and seg["start"] is not None:
            close = (seg["start"] - prev["end"]) <= max_gap
        if prev is not None and prev["speaker"] == seg["speaker"] and close:
            prev["text"] += " " + seg["text"]
            prev["end"] = seg["end"]
            prev["timing"] = prev["timing"] if prev["timing"] == seg["timing"] else (
                "none" if "none" in (prev["timing"], seg["timing"]) else "estimated")
        else:
            turns.append(dict(seg))
    for i, t in enumerate(turns):
        t["index"] = i
        t["words"] = len(t["text"].split())
        valid = t["start"] is not None and t["end"] is not None and t["end"] >= t["start"]
        t["duration"] = float(t["end"]) - float(t["start"]) if valid else None
        t["invalid_time"] = (t["start"] is not None and t["end"] is not None and not valid)
    return turns
