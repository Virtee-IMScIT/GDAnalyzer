"""Module 8 (part) - Downloadable CSV and PDF reports built from a pipeline result."""
import io
import re

import pandas as pd

from modules.feedback import (DISCLAIMER, FILLER_NOTE, FLUENCY_NOTE, INDICATOR_DISCLAIMER, INITIATIVE_NOTE, NOVELTY_NOTE,
                              PACE_NOTE, PARTICIPATION_NOTE, PAUSE_NOTE, REPETITION_NOTE, SIMILARITY_NOTE,
                              SCORE_EXPLANATION, STRUCTURE_NOTE, TIME_NOTE, TONE_NOTE, VOCAB_NOTE)
from modules.visual_analysis import VIDEO_VIEW_NOTE, VISUAL_DISCLAIMER

METHOD_NOTE = ("Scores (0-100) are rule-based practice indicators, not predictions from a trained model, and not a "
               "measure of intelligence, personality, confidence or job suitability. Weights and thresholds used "
               "for this report are listed below.")
TIMING_LABEL = {"measured": "MEASURED", "estimated": "ESTIMATED", "none": "UNAVAILABLE"}
DATA_QUALITY_LEGEND = ("MEASURED = timestamps taken from audio transcription; ESTIMATED = typed, pasted or edited "
                       "timestamps; EXPERIMENTAL = optional visual indicators (approximate); UNAVAILABLE = could not "
                       "be computed for this input (nothing is invented).")
METHOD_NOTES = [DATA_QUALITY_LEGEND, SCORE_EXPLANATION, METHOD_NOTE, SIMILARITY_NOTE, PARTICIPATION_NOTE, STRUCTURE_NOTE, INITIATIVE_NOTE, REPETITION_NOTE,
                PACE_NOTE, FILLER_NOTE, PAUSE_NOTE, FLUENCY_NOTE, TIME_NOTE, VOCAB_NOTE, NOVELTY_NOTE, TONE_NOTE,
                INDICATOR_DISCLAIMER, VISUAL_DISCLAIMER, VIDEO_VIEW_NOTE]


def _rows(result):
    """(speaker, indicators) in participation order."""
    return [(spk, result.get("indicators", {}).get(spk)) for spk in result["participation"]["speaker"]]


def participation_frame(result):
    """Participation statistics plus the time-utilization indicator."""
    out = result["participation"].copy()
    cols = {"allocated_seconds": [], "used_seconds": [], "utilization_pct": [], "remaining_seconds": [],
            "over_slot": [], "utilization_label": [], "timing_basis": []}
    for spk, ind in _rows(result):
        t = ind["speech"]["time"] if ind else {"available": False, "label": "Time Utilization Indicator"}
        cols["utilization_label"].append(t.get("label"))
        cols["timing_basis"].append(TIMING_LABEL[ind["speech"]["timing_basis"]] if ind else "UNAVAILABLE")
        cols["allocated_seconds"].append(t.get("allocated_seconds") if t.get("available") else None)
        cols["used_seconds"].append(t.get("used_seconds"))
        cols["utilization_pct"].append(t.get("utilization_pct"))
        cols["remaining_seconds"].append(t.get("remaining_seconds"))
        cols["over_slot"].append(t.get("over_slot") if t.get("available") else None)
    for k, v in cols.items():
        out[k] = v
    return out


def scores_frame(result):
    """Overall practice score and its dimensions (speech_quality / novelty only count if weighted in config.py)."""
    rows = []
    for spk in result["participation"]["speaker"]:
        sc = result["scores"][spk]
        rows.append({"speaker": spk, "overall_practice_score": sc["overall"], "relevance": sc["relevance"],
                     "participation": sc["participation"], "structure_heuristic": sc["structure"],
                     "initiative": sc["initiative"], "speech_fluency_indicator": sc.get("speech_quality"),
                     "contribution_novelty_indicator": sc.get("novelty")})
    return pd.DataFrame(rows)


def speech_frame(result):
    """Speech quality indicators."""
    rows = []
    for spk, ind in _rows(result):
        if not ind:
            continue
        sp = ind["speech"]
        pz = sp["pauses"]
        rows.append({"speaker": spk, "words": sp["words"], "speaking_seconds": sp["speaking_seconds"],
                     "timing_basis": TIMING_LABEL[sp["timing_basis"]], "wpm": sp["wpm"], "pace_vs_configured_range": sp["pace"],
                     "filler_count": sp["fillers"]["count"], "fillers_per_100_words": sp["fillers"]["per_100_words"],
                     "pause_count": pz.get("count"), "pause_total_seconds": pz.get("total_seconds"),
                     "pause_average_seconds": pz.get("average_seconds"), "pause_longest_seconds": pz.get("longest_seconds"), "pause_long_count": pz.get("long_count"),
                     "pause_note": None if pz.get("available") else pz.get("reason"),
                     "speech_fluency_indicator": sp["fluency"]["score"], "fluency_note": sp["fluency"]["note"]})
    return pd.DataFrame(rows)


def content_frame(result):
    """Content indicators: relevance, vocabulary diversity, structure heuristic, contribution novelty."""
    rows = []
    for spk, ind in _rows(result):
        if not ind:
            continue
        v, n = ind["vocabulary"], ind["novelty"]
        rows.append({"speaker": spk, "relevance_score": result["scores"][spk]["relevance"],
                     "structure_heuristic_score": result["scores"][spk]["structure"],
                     "total_words": v["total_words"], "unique_words": v["unique_words"],
                     "vocabulary_diversity_ttr": v["type_token_ratio"], "repeated_word_count": v["repeated_word_count"],
                     "top_repeated_words": ", ".join(f"{w} x{c}" for w, c in v["top_repeated"]),
                     "potentially_new_turns": n["new"], "potentially_repeated_turns": n["repeated"],
                     "novelty_indicator_pct_new": n["score"]})
    return pd.DataFrame(rows)


def tone_frame(result):
    """Text Tone Indicator: share of sentences per tone (empty if the sentiment library is unavailable)."""
    rows = []
    for spk, ind in _rows(result):
        tone = ind["tone"] if ind else None
        if tone:
            rows.append({"speaker": spk, "sentences_judged": tone["n"], "positive_pct": tone["Positive"],
                         "neutral_pct": tone["Neutral"], "negative_pct": tone["Negative"]})
    return pd.DataFrame(rows)


def visual_frame(result):
    """Experimental visual indicators (empty when no video was analysed)."""
    vis = result.get("visual")
    if not vis or vis.get("status") != "ok":
        return pd.DataFrame()
    rows = []
    for label, g in vis["groups"].items():
        if not g.get("frames"):
            rows.append({"group": label, "frames": 0, "warnings": " | ".join(g.get("warnings", []))})
            continue
        hm, hd, po, ex = g["head_movement"], g["hand_movement"], g["posture"], g["expression"]
        rows.append({"group": label, "frames": g["frames"], "reliable": g["reliable"],
                     "face_visibility_pct": g["face_visibility_pct"], "camera_facing_pct": g["camera_facing_pct"],
                     "multiple_faces_pct": g["multiple_faces_pct"], "head_movement_events_per_min": hm["per_minute"],
                     "head_movement_level": hm["level"],
                     "hand_movement_ratio_pct": hd["movement_ratio_pct"] if hd else None,
                     "shoulders_visible_pct": po["shoulders_visible_pct"] if po else None,
                     "posture_tilt_std_degrees": po["tilt_std_degrees"] if po else None,
                     "observed_expression_distribution": None if not ex else ", ".join(
                         f"{k} {v:.0f}%" for k, v in ex.items() if k != "n"),
                     "warnings": " | ".join(g["warnings"])})
    return pd.DataFrame(rows)


def feedback_frame(result):
    """One row per feedback item (speaker, type, message, evidence)."""
    rows = [{"speaker": spk, "type": it["type"], "message": it["message"], "evidence": it["evidence"]}
            for spk, items in result["feedback"].items() for it in items]
    return pd.DataFrame(rows, columns=["speaker", "type", "message", "evidence"])


def _meta_lines(result):
    m = result["meta"]
    lines = [f"Topic: {result['topic']}", f"Generated: {m['generated_at']}", f"Embedder: {m['embedder']}",
             f"Relevance thresholds: relevant >= {m['relevant_threshold']}, borderline >= {m['borderline_threshold']}",
             "Score weights (normalised): " + ", ".join(f"{k}={v:.2f}" for k, v in m["weights"].items())]
    lines += [f"Warning: {w}" for w in result["warnings"]]
    lines += [f"Note: {n}" for n in METHOD_NOTES]
    return lines


def _fmt(v):
    return "n/a" if v is None else f"{v:.1f}"


def participants_frame(result):
    """One row per participant: participation stats + scores."""
    part = result["participation"].copy()
    for dim in ("relevance", "participation", "structure", "initiative", "speech_quality", "overall"):
        part[f"{dim}_score"] = [result["scores"][s][dim] for s in part["speaker"]]
    return part


def turns_frame(result):
    """One row per speaking turn with relevance label."""
    rows = pd.DataFrame(result["relevance_rows"])
    if rows.empty:
        return rows
    starts = {t["index"]: t["start"] for t in result["turns"]}
    rows.insert(2, "start_seconds", rows["index"].map(starts))
    return rows


def to_csv_bytes(result):
    """CSV: header notes, then PARTICIPATION, OVERALL PRACTICE SCORE, SPEECH QUALITY, CONTENT ANALYSIS, TEXT TONE,
    VISUAL INDICATORS, FEEDBACK, LIMITATIONS and TURNS sections."""
    buf = io.StringIO()
    if result["meta"].get("demo"):
        buf.write("# " + DEMO_NOTICE + "\n")
    for line in _meta_lines(result):
        buf.write("# " + line + "\n")
    buf.write("# " + DISCLAIMER + "\n")
    buf.write("# Data quality legend: " + DATA_QUALITY_LEGEND + "\n")
    vis = result.get("visual")
    if vis and vis.get("status") == "ok":
        buf.write("# EXPERIMENTAL visual indicators below are approximate and not validated measurements.\n")

    def section(title, frame, empty_note="Not available / not run for this analysis."):
        buf.write("\n# " + title + "\n")
        if frame is None or frame.empty:
            buf.write("# " + empty_note + "\n")
        else:
            frame.round(2).to_csv(buf, index=False)

    section("PARTICIPATION", participation_frame(result))
    section("OVERALL PRACTICE SCORE", scores_frame(result))
    section("SPEECH QUALITY", speech_frame(result))
    section("CONTENT ANALYSIS", content_frame(result))
    section("TEXT TONE", tone_frame(result), "Text tone unavailable (sentiment library not installed or no sentences).")
    section("VISUAL INDICATORS", visual_frame(result), "No video was analysed (audio/transcript only).")
    section("FEEDBACK", feedback_frame(result))
    buf.write("\n# LIMITATIONS\n")
    for note in METHOD_NOTES:
        buf.write("# " + note + "\n")
    section("TURNS", turns_frame(result))
    return buf.getvalue().encode("utf-8")


DEMO_NOTICE = "DEMO DATA - invented sample transcript, not a real discussion and not an evaluation result."


def _latin(text):
    """FPDF core fonts only support latin-1; replace anything else, and let very long
    unbroken words wrap (fpdf raises an error if a single word is wider than the page)."""
    text = str(text).encode("latin-1", "replace").decode("latin-1")
    return re.sub(r"(\S{40})(?=\S)", r"\1 ", text)


def to_pdf_bytes(result):
    """Simple, readable PDF report."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    width = pdf.w - pdf.l_margin - pdf.r_margin

    def write(text, size=10, style="", gap=5):
        pdf.set_font("Helvetica", style, size)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(width, gap, _latin(text))

    write("Group Discussion Practice Report", 18, "B", 9)
    write(f"Topic: {result['topic']}", 11)
    write(f"Generated: {result['meta']['generated_at']}   |   Embedder: {result['meta']['embedder']}")
    write(SCORE_EXPLANATION, 9, "I", 4)
    pdf.ln(2)
    if result["meta"].get("demo"):
        write(DEMO_NOTICE, 10, "B")
    write(DISCLAIMER, 9, "I")
    for w in result["warnings"]:
        write(f"Note: {w}", 9)
    pdf.ln(3)

    if result["participation"].empty:
        write("No participants were found in this analysis.", 10)
    for _, row in result["participation"].iterrows():
        spk = row["speaker"]
        s = result["scores"][spk]
        write(spk, 13, "B", 7)
        write(f"Overall practice score: {_fmt(s['overall'])}/100   (relevance {_fmt(s['relevance'])}, "
              f"participation {_fmt(s['participation'])}, structure {_fmt(s['structure'])}, "
              f"initiative {_fmt(s['initiative'])})")
        secs = "n/a" if pd.isna(row["speaking_seconds"]) else f"{row['speaking_seconds']:.0f}s"
        time_share = "n/a" if pd.isna(row["time_share_pct"]) else f"{row['time_share_pct']:.0f}%"
        write(f"Turns: {int(row['turns'])}   Words: {int(row['words'])}   Speaking time: {secs}   "
              f"Time share: {time_share}   Word share: {row['word_share_pct']:.0f}%")
        ind = result.get("indicators", {}).get(spk)
        if ind:
            sp = ind["speech"]
            wpm = "n/a" if sp["wpm"] is None else f"{sp['wpm']:.0f} ({sp['pace']})"
            rate = "n/a" if sp["fillers"]["per_100_words"] is None else f"{sp['fillers']['per_100_words']:.1f}/100 words"
            pz = sp["pauses"]
            pauses = (f"{pz['count']} pause(s), avg {pz['average_seconds']:.1f}s, longest {pz['longest_seconds']:.1f}s"
                      if pz.get("available") else "unavailable (needs audio-measured timestamps)")
            write(f"SPEECH QUALITY - WPM: {wpm}; fillers: {sp['fillers']['count']} ({rate}); pauses: {pauses}; "
                  f"long pauses: {pz['long_count'] if pz.get('available') else 'n/a'}; "
                  f"Speech Fluency Indicator: {_fmt(sp['fluency']['score'])}/100 (timing: {TIMING_LABEL[sp['timing_basis']]})", 9)
            t = sp["time"]
            if t.get("available"):
                write(f"{t['label'].upper()} - allocated {t['allocated_seconds']:.0f}s, used {t['used_seconds']:.0f}s, "
                      f"utilization {t['utilization_pct']:.1f}%, remaining {t['remaining_seconds']:.0f}s"
                      + (" - OVER the allotted time" if t["over_slot"] else ""), 9)
            v, n = ind["vocabulary"], ind["novelty"]
            ttr = "n/a" if v["type_token_ratio"] is None else f"{v['type_token_ratio']:.2f}"
            write(f"CONTENT - words {v['total_words']}, unique {v['unique_words']}, Vocabulary Diversity Indicator {ttr}, "
                  f"repeated words {v['repeated_word_count']}; Contribution Novelty: {n['new']} potentially new / "
                  f"{n['repeated']} potentially repeated turn(s)", 9)
            tone = ind["tone"]
            if tone and tone["n"]:
                write(f"TEXT TONE (estimate, {tone['n']} sentence(s)) - Positive {tone['Positive']:.0f}%, "
                      f"Neutral {tone['Neutral']:.0f}%, Negative {tone['Negative']:.0f}%", 9)
            elif result.get("tone_error"):
                write("TEXT TONE - unavailable (sentiment library not installed)", 9)
        for item in result["feedback"].get(spk, []):
            tag = {"strength": "[+]", "improve": "[Practice]", "info": "[Info]"}[item["type"]]
            write(f"{tag} {item['message']}", 10, "", 5)
            write(f"      Evidence: {item['evidence']}", 8, "I", 4)
        pdf.ln(3)

    vis = result.get("visual")
    write("Visual indicators (EXPERIMENTAL)", 12, "B", 7)
    if vis and vis.get("status") == "ok":
        write(VISUAL_DISCLAIMER, 8, "I", 4)
        write(VIDEO_VIEW_NOTE, 8, "I", 4)
        for label, g in vis["groups"].items():
            if not g.get("frames"):
                write(f"{label}: no frames available", 9)
                continue
            hm = g["head_movement"]
            write(f"{label}: face visibility {g['face_visibility_pct']:.0f}%, camera-facing {g['camera_facing_pct']:.0f}%, "
                  f"head movement {hm['level']}, frames {g['frames']}, reliable: {'yes' if g['reliable'] else 'NO'}", 9)
            for w in g["warnings"]:
                write("  Warning: " + w, 8, "I", 4)
    else:
        write("No video was analysed (audio/transcript only).", 9)
    pdf.ln(3)
    write("Method and limitations", 12, "B", 7)
    m = result["meta"]
    write(f"Relevance thresholds: relevant >= {m['relevant_threshold']}, borderline >= {m['borderline_threshold']}. "
          "Score weights (normalised): " + ", ".join(f"{k} {v:.2f}" for k, v in m["weights"].items()) + ".", 9)
    for note in METHOD_NOTES:
        write("- " + note, 9)
    return bytes(pdf.output())
