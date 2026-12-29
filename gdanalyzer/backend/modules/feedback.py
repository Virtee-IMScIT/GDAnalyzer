"""Module 7 - Evidence-linked practice feedback.

Every message carries the measurement it is based on. No judgments about
personality, intelligence, confidence or employability are made.
"""
import config
from modules.relevance import OFF_TOPIC, TOO_SHORT

DISCLAIMER = ("This is practice feedback from simple, transparent measurements - "
              "not a definitive assessment of ability or a hiring decision.")


SIMILARITY_NOTE = ("Similarity is an estimate of how close a contribution's wording and meaning is to the topic. "
                   "It is not a probability and not proof that a point is right, wrong or off-topic.")
PARTICIPATION_NOTE = ("Participation compares your share of talk with an equal share. Speaking more does not "
                      "mean performing better.")
STRUCTURE_NOTE = ("Structure is a heuristic indicator based on reasoning/example markers. It does not evaluate the "
                  "actual quality, correctness, depth, or logic of an argument.")
INITIATIVE_NOTE = ("Initiative is estimated from how early a participant contributes. It does not measure "
                   "leadership or confidence.")
REPETITION_NOTE = ("Repetition detection identifies turns with high semantic similarity. It does not prove that the "
                   "participant repeated an idea unnecessarily.")


INDICATOR_DISCLAIMER = ("These indicators are automated estimates for practice and demonstration. They are not "
                        "psychological assessments, hiring decisions, or definitive measures of ability.")
SCORE_EXPLANATION = ("Overall Practice Score is a transparent rule-based indicator calculated from measurable discussion "
                     "features. It is not a trained ML prediction, hiring score, psychological assessment, or guarantee "
                     "of interview performance.")
FILLER_NOTE = ("Filler words are found with a configurable word list. Words like 'like' or 'actually' are counted only "
               "when set off by commas, so counts are approximate. Speech-to-text often omits 'um/uh', so audio "
               "transcripts tend to under-count fillers.")
PACE_NOTE = ("Words per minute is words divided by the speaking time of the transcript segments; it is compared with a "
             "configurable descriptive range, not judged good or bad.")
PAUSE_NOTE = ("Pauses are silent gaps inside one speaker's speech and are only measured when timestamps come from audio "
              "transcription; typed or pasted timestamps are estimates and are never used for pauses.")
FLUENCY_NOTE = ("The Speech Fluency Indicator combines filler rate, pause share and long pauses with the weights in "
                "config.py. It reflects measurable disfluencies only, not language ability, confidence or "
                "communication skill.")
VOCAB_NOTE = ("Vocabulary Diversity Indicator = unique words / total words. It falls as speeches get longer and does "
              "not measure intelligence or language proficiency.")
NOVELTY_NOTE = ("Contribution Novelty Indicator compares each turn with earlier turns using semantic similarity. "
                "'Potentially new contribution' is an estimate, not proof that someone generated a new idea.")
TIME_NOTE = ("Time Utilization Indicator compares speaking time with an allotted slot. It is not a rule violation "
             "unless the discussion really used fixed speaking slots.")
TONE_NOTE = ("Sentiment analysis estimates the emotional tone of the words used; it does not determine a person's "
             "actual emotions or personality.")


def _excerpt(text, n=70):
    return text if len(text) <= n else text[:n].rstrip() + "..."


def _item(kind, message, evidence):
    return {"type": kind, "message": message, "evidence": evidence}


def generate_feedback(speaker, scores, participation_row, shares, rel_rows, turns, repetitions, share_col,
                      indicators=None):
    """List of {"type": 'strength'|'improve'|'info', "message", "evidence"} for one speaker.

    shares: {labelled speaker: share of talk among labelled speakers (%)} from scoring.known_shares.
    """
    if speaker == config.UNKNOWN_SPEAKER:
        lines = len([t for t in turns if t["speaker"] == speaker])
        return [_item("info", "This speech is not attributed to a participant, so no participant-level score or "
                      "practice feedback is given. Assign speaker labels (Step 2) to enable them.",
                      f"{lines} turn(s) have no speaker label.")]
    n_speakers = len(shares)
    items = []
    judged = [r for r in rel_rows if r["label"] != TOO_SHORT]
    off = [r for r in judged if r["label"] == OFF_TOPIC]

    # relevance
    if scores["relevance"] is None:
        items.append(_item("info", "Not enough substantial contributions to estimate topic relevance.",
                           f"{len(rel_rows)} contribution(s), none long enough to judge."))
    elif scores["relevance"] >= config.STRONG_RELEVANCE_POINTS and not off:
        items.append(_item("strength", "Your contributions were generally relevant to the topic.",
                           f"Mean relevance {scores['relevance']:.0f}/100 over {len(judged)} contribution(s)."))
    elif off or scores["relevance"] < config.WEAK_RELEVANCE_POINTS:
        example = f' For example: "{_excerpt(off[0]["text"])}"' if off else ""
        items.append(_item("improve", "Some contributions looked weakly connected to the topic. "
                           "Try linking each point back to the question being discussed." + example,
                           f"{len(off)} of {len(judged)} judged contribution(s) were below the off-topic "
                           f"threshold (mean relevance {scores['relevance']:.0f}/100). Similarity is an estimate."))

    # participation (only meaningful with 2+ speakers)
    if n_speakers >= 2 and participation_row is not None and speaker in shares:
        share = shares[speaker]
        fair = 100.0 / n_speakers
        basis = "speaking time" if share_col == "time_share_pct" else "words spoken"
        if share > fair * config.DOMINANT_SHARE_RATIO:
            items.append(_item("improve", "You held a large share of the discussion. Consider inviting others in - "
                               "balance matters more than volume.",
                               f"{share:.0f}% of {basis} among labelled speakers vs a {fair:.0f}% equal share."))
        elif share < fair * config.QUIET_SHARE_RATIO:
            items.append(_item("improve", "Try contributing a little more often so your ideas are heard.",
                               f"{share:.0f}% of {basis} among labelled speakers vs a {fair:.0f}% equal share."))
        else:
            items.append(_item("strength", "Your share of the discussion was reasonably balanced.",
                               f"{share:.0f}% of {basis} among labelled speakers vs a {fair:.0f}% equal share."))
        if participation_row["turns"] < config.MIN_TURNS_TARGET:
            items.append(_item("improve", "Aim for a few more turns so you can respond to others' points.",
                               f"{int(participation_row['turns'])} turn(s); target is {config.MIN_TURNS_TARGET}."))

    # structure
    if scores["structure"] is not None:
        if scores["structure"] >= 100:
            items.append(_item("strength", "You often used reasons or examples to support your points.",
                               "Reasoning/example wording found in at least "
                               f"{int(config.STRUCTURE_FULL_MARK_RATIO * 100)}% of your turns."))
        else:
            items.append(_item("improve", "Try supporting your main points with specific examples or reasons "
                               "(e.g. 'for example...', 'because...').",
                               f"Score {scores['structure']:.0f}/100 from the structure marker heuristic "
                               "(it cannot judge the quality of reasoning)."))

    # initiative
    if scores["initiative"] is not None and scores["initiative"] < 40 and participation_row is not None:
        items.append(_item("improve", "Consider contributing earlier in the discussion.",
                           f"Your first turn was turn {int(participation_row['first_turn_index']) + 1} "
                           f"of {len(turns)} (initiative is not a measure of leadership)."))

    # repetition
    mine = [r for r in repetitions if r[0] == speaker]
    if mine:
        items.append(_item("improve", "Avoid repeating the same point without adding new information.",
                           f"{len(mine)} pair(s) of your turns were very similar "
                           f"(highest similarity {max(r[3] for r in mine):.2f}; an estimate, not proof of repetition)."))

    # speech quality, time slot and novelty (only when the indicator was measurable)
    if indicators:
        speech = indicators["speech"]
        rate = speech["fillers"]["per_100_words"]
        if rate is not None and speech["words"] >= config.MIN_WORDS_FOR_SPEECH_STATS \
                and rate >= config.FILLER_RATE_FEEDBACK_PER_100:
            top = ", ".join(f"'{w}' x{c}" for w, c in sorted(speech["fillers"]["found"].items(), key=lambda kv: -kv[1])[:3])
            items.append(_item("improve", "Try replacing filler words with a short silent pause.",
                               f"{speech['fillers']['count']} filler word(s), {rate:.1f} per 100 words ({top}). "
                               "Filler detection is a word-list heuristic."))
        pauses = speech["pauses"]
        if pauses.get("available") and pauses["long_count"]:
            items.append(_item("improve", "Some pauses were long; a brief outline of your points may help you keep going.",
                               f"{pauses['long_count']} pause(s) of at least {config.LONG_PAUSE_SECONDS:.0f} s "
                               f"(longest {pauses['longest_seconds']:.1f} s)."))
        time = speech["time"]
        if time.get("available"):
            pct = time["utilization_pct"]
            if pct < config.LOW_TIME_UTILIZATION_PCT:
                items.append(_item("improve", "You used a small part of the available speaking time; consider developing your points further.",
                                   f"Used {time['used_seconds']:.0f} s of {time['allocated_seconds']:.0f} s ({pct:.0f}%)."
                                   + ("" if speech["timing_basis"] == "measured" else " Timing is estimated.")))
            elif pct > config.HIGH_TIME_UTILIZATION_PCT:
                items.append(_item("improve", "You spoke for longer than the allotted time; practise a tighter summary.",
                                   f"Used {time['used_seconds']:.0f} s of {time['allocated_seconds']:.0f} s ({pct:.0f}%)."))
        nov = indicators["novelty"]
        if nov["judged"] >= 3 and nov["score"] is not None and nov["score"] < config.LOW_NOVELTY_SHARE_PCT:
            items.append(_item("improve", "Many of your points were similar to earlier ones; try adding a fresh angle or example.",
                               f"{nov['repeated']} of {nov['judged']} judged contribution(s) were semantically close to "
                               "earlier turns (an estimate, not proof they added nothing)."))
    return items
