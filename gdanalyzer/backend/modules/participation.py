"""Module 5 - Participation statistics. Speaking more does NOT mean performing better."""
import numpy as np
import pandas as pd

COLUMNS = ["speaker", "turns", "words", "speaking_seconds", "time_share_pct", "word_share_pct",
           "first_turn_index"]


def durations_available(turns):
    """True only if every turn has a measured duration."""
    return bool(turns) and all(t["duration"] is not None for t in turns)


def compute_participation(turns):
    """One row per speaker: turns, words, speaking time and shares. Empty input -> empty frame."""
    if not turns:
        return pd.DataFrame(columns=COLUMNS)
    has_time = durations_available(turns)
    rows = {}
    for t in turns:
        r = rows.setdefault(t["speaker"], {"speaker": t["speaker"], "turns": 0, "words": 0,
                                           "speaking_seconds": 0.0, "first_turn_index": t["index"]})
        r["turns"] += 1
        r["words"] += t["words"]
        if has_time:
            r["speaking_seconds"] += t["duration"]
    df = pd.DataFrame(rows.values())
    total_words = df["words"].sum()
    df["word_share_pct"] = (df["words"] / total_words * 100).round(1) if total_words else 0.0
    if has_time and df["speaking_seconds"].sum() > 0:
        df["speaking_seconds"] = df["speaking_seconds"].round(1)
        df["time_share_pct"] = (df["speaking_seconds"] / df["speaking_seconds"].sum() * 100).round(1)
    else:
        df["speaking_seconds"] = np.nan
        df["time_share_pct"] = np.nan
    return df[COLUMNS].sort_values("speaking_seconds" if has_time else "words", ascending=False).reset_index(drop=True)


def share_column(df):
    """Which share to use: speaking time when measured, otherwise word share."""
    if df.empty:
        return "word_share_pct"
    return "time_share_pct" if df["time_share_pct"].notna().all() else "word_share_pct"
