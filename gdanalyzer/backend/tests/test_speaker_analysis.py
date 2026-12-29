from modules import speaker_analysis as sa


def test_parse_labelled_transcript_with_timestamps():
    text = "[00:00] Asha: Hello everyone.\n[00:10] Ben: Hi there, nice to meet you all.\ncontinued line"
    segs = sa.parse_labelled_transcript(text)
    assert [s["speaker"] for s in segs] == ["Asha", "Ben"]
    assert segs[0]["end"] == 10
    assert segs[1]["text"].endswith("continued line")
    assert segs[1]["end"] > segs[1]["start"]  # estimated end of last line


def test_parse_without_timestamps_has_no_durations():
    segs = sa.parse_labelled_transcript("Asha: Hello.\nBen: Hi.")
    assert all(s["start"] is None and s["end"] is None for s in segs)


def test_missing_speaker_labels_stay_unlabelled():
    segs = sa.parse_labelled_transcript("just some text without a speaker")
    assert segs[0]["speaker"] == "Unlabelled speaker"
    assert not sa.has_known_speakers(segs)


def test_merge_turns_merges_same_speaker_close_together():
    segs = [{"start": 0, "end": 2, "text": "a b", "speaker": "A"},
            {"start": 2.5, "end": 4, "text": "c d", "speaker": "A"},
            {"start": 4.2, "end": 6, "text": "e f", "speaker": "B"},
            {"start": 20, "end": 22, "text": "g h", "speaker": "B"}]
    turns = sa.merge_turns(segs)
    assert [t["speaker"] for t in turns] == ["A", "B", "B"]  # big gap splits B
    assert turns[0]["text"] == "a b c d" and turns[0]["duration"] == 4


def test_assign_speakers_from_diarization_by_overlap():
    segs = [{"start": 0, "end": 5, "text": "x", "speaker": "?"}, {"start": 50, "end": 55, "text": "y", "speaker": "?"}]
    out = sa.assign_speakers_from_diarization(segs, [(0, 4, "Speaker 1"), (4, 6, "Speaker 2")])
    assert out[0]["speaker"] == "Speaker 1"
    assert out[1]["speaker"] == "Unlabelled speaker"
