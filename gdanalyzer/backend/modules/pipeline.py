"""Glue: segments + topic -> complete analysis result (used by the app, tests and scripts)."""
from datetime import datetime

import config
from modules import feedback as fb
from modules import content_analysis, participation, relevance, scoring, sentiment, speaker_analysis
from modules import speech_quality, visual_analysis


def run_analysis(segments, topic, embedder, relevant_threshold=None, borderline_threshold=None, weights=None,
                 is_demo=False, slot_seconds=None, fixed_slots=False, expected_participants=None,
                 visual_raw=None, visual_mode="whole", visual_participant=None):
    """Run every analysis and build the result. Raises ValueError on unusable input.

    slot_seconds / fixed_slots / expected_participants configure the time-utilization indicator.
    visual_raw is the (optional) output of visual_analysis.analyze_video, or a {"status": "failed"/"unavailable",
    "message": ...} dict; visual_mode is "whole" or "speaker_turns".
    """
    if not topic or not topic.strip():
        raise ValueError("Please enter the discussion topic.")
    relevant_threshold, borderline_threshold = relevance.validate_thresholds(relevant_threshold, borderline_threshold)
    weights = scoring.validate_weights(weights)
    turns = speaker_analysis.merge_turns(segments)
    if not turns:
        raise ValueError("The transcript is empty - there is nothing to analyse.")

    rows, vectors = relevance.analyze_relevance(topic, turns, embedder, relevant_threshold, borderline_threshold)
    reps = relevance.find_repetitions(rows, vectors)
    part = participation.compute_participation(turns)
    shares, share_col = scoring.known_shares(part)

    # ---- speech, content and tone indicators (shown separately; optional score dimensions default to weight 0)
    clean = speaker_analysis.clean_segments(segments)
    novelty = content_analysis.novelty_rows(rows, vectors)
    tone_error, tone = None, {}
    try:
        tone = sentiment.tone_for_speakers(turns)
    except sentiment.SentimentUnavailable as exc:
        tone_error = str(exc)
    indicators, extra = {}, {}
    for spk in part["speaker"]:
        speech = speech_quality.speaker_speech_stats(clean, turns, spk, slot_seconds, fixed_slots)
        if spk == config.UNKNOWN_SPEAKER:      # a bucket of unlabelled lines is not a participant with a slot
            speech["time"] = speech_quality.time_utilization(None, slot_seconds, fixed_slots)
        text = " ".join(t["text"] for t in turns if t["speaker"] == spk)
        nov = content_analysis.novelty_summary(novelty, spk)
        indicators[spk] = {"speech": speech, "vocabulary": content_analysis.vocabulary_stats(text),
                           "novelty": nov, "tone": tone.get(spk)}
        extra[spk] = {"speech_quality": speech["fluency"]["score"], "novelty": nov["score"]}
    scores = scoring.compute_scores(part, rows, turns, weights, extra)

    feedback = {}
    for _, prow in part.iterrows():
        spk = prow["speaker"]
        feedback[spk] = fb.generate_feedback(
            spk, scores[spk], prow, shares, [r for r in rows if r["speaker"] == spk], turns, reps, share_col,
            indicators.get(spk))

    warnings = []
    if not speaker_analysis.has_known_speakers(segments):
        warnings.append("No speaker labels were provided, so all speech is grouped as one unlabelled speaker. "
                        "Participant comparison and balance scores are not available.")
    elif any(t["speaker"] == config.UNKNOWN_SPEAKER for t in turns):
        warnings.append("Some turns are still unlabelled and are grouped together.")
    if any(t.get("invalid_time") for t in turns):
        warnings.append("Some lines have invalid timestamps (end before start); speaking time was not used.")
    if not participation.durations_available(turns):
        warnings.append("Speaking time is not available for every line, so participation shares use word counts.")
    if len([s for s in shares]) == 1:
        warnings.append("Only one labelled speaker: comparison, balance and initiative scores are not available.")

    if expected_participants and shares and len(shares) > expected_participants:
        warnings.append(f"{len(shares)} labelled speakers were found but {expected_participants} participants were "
                        "expected; check the speaker labels.")
    if tone_error:
        warnings.append(tone_error)

    visual = None
    if visual_raw is not None:
        if visual_raw.get("status") == "ok":
            visual = {"status": "ok", "groups": visual_analysis.attribute(visual_raw, turns, visual_mode, visual_participant),
                      "warnings": list(visual_raw.get("warnings", [])), "mode": visual_mode,
                      "capabilities": visual_raw.get("capabilities", {}),
                      "analysed_seconds": visual_raw.get("analysed_seconds"), "interval": visual_raw.get("interval")}
        else:
            visual = {"status": visual_raw.get("status", "failed"), "message": visual_raw.get("message", ""),
                      "groups": {}, "warnings": []}

    return {
        "topic": topic.strip(),
        "indicators": indicators,
        "novelty_rows": novelty,
        "tone_error": tone_error,
        "visual": visual,
        "settings": {"slot_seconds": config.DEFAULT_SLOT_SECONDS if slot_seconds is None else slot_seconds,
                     "fixed_slots": bool(fixed_slots), "expected_participants": expected_participants},
        "turns": turns,
        "relevance_rows": rows,
        "participation": part,
        "scores": scores,
        "feedback": feedback,
        "repetitions": reps,
        "share_column": share_col,
        "known_shares": shares,
        "warnings": warnings,
        "meta": {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "demo": bool(is_demo),
            "embedder": getattr(embedder, "name", type(embedder).__name__),
            "relevant_threshold": relevant_threshold,
            "borderline_threshold": borderline_threshold,
            "weights": dict(weights),
        },
    }
