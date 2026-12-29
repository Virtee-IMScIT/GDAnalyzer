import math

from modules import participation as p
from modules.speaker_analysis import merge_turns


def test_speaking_time_turns_and_shares(segments):
    df = p.compute_participation(merge_turns(segments))
    asha = df[df.speaker == "Asha"].iloc[0]
    assert asha["turns"] == 2
    assert asha["speaking_seconds"] == 26          # 10 + 16
    assert df["time_share_pct"].sum() == 100 or abs(df["time_share_pct"].sum() - 100) < 0.2
    assert asha["time_share_pct"] == 65.0          # 26 of 40 seconds


def test_without_timestamps_uses_words_only():
    segs = [{"start": None, "end": None, "speaker": "A", "text": "one two three"},
            {"start": None, "end": None, "speaker": "B", "text": "four"}]
    df = p.compute_participation(merge_turns(segs))
    assert math.isnan(df["speaking_seconds"].iloc[0])
    assert p.share_column(df) == "word_share_pct"
    assert df.set_index("speaker").loc["A", "word_share_pct"] == 75.0


def test_empty_input_gives_empty_frame():
    assert p.compute_participation([]).empty
