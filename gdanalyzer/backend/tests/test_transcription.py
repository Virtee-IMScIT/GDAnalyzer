import pytest

from modules import transcription as tr


def test_valid_upload_passes():
    tr.validate_upload("meeting.mp3", 1000)


@pytest.mark.parametrize("name,size", [("a.txt", 10), ("noext", 10), ("", 10)])
def test_unsupported_or_missing_name(name, size):
    with pytest.raises(tr.InvalidUploadError):
        tr.validate_upload(name, size)


def test_empty_file_rejected():
    with pytest.raises(tr.InvalidUploadError, match="empty"):
        tr.validate_upload("a.wav", 0)


def test_too_large_rejected():
    with pytest.raises(tr.InvalidUploadError, match="larger"):
        tr.validate_upload("a.wav", 10_000 * 1024 * 1024)


class _Seg:
    def __init__(self, s, e, t):
        self.start, self.end, self.text = s, e, t


class _Info:
    duration = 10


class FakeModel:
    def __init__(self, segs):
        self.segs = segs

    def transcribe(self, path, **kwargs):
        return iter(self.segs), _Info()


def test_transcribe_returns_segments_with_timestamps():
    out = tr.transcribe_audio("x.wav", model=FakeModel([_Seg(0, 2, " Hello "), _Seg(2, 4, "   ")]))
    assert out == [{"start": 0.0, "end": 2.0, "text": "Hello", "speaker": "Unlabelled speaker",
                    "timing": "measured"}]


def test_no_speech_raises_empty_transcript():
    with pytest.raises(tr.EmptyTranscriptError):
        tr.transcribe_audio("x.wav", model=FakeModel([]))


def test_model_failure_becomes_transcription_error():
    class Broken:
        def transcribe(self, *a, **k):
            raise RuntimeError("corrupt audio")
    with pytest.raises(tr.TranscriptionError, match="corrupt"):
        tr.transcribe_audio("x.wav", model=Broken())


def test_temp_file_roundtrip():
    path = tr.save_upload_to_temp(b"abc", "a.wav")
    import os
    assert os.path.exists(path)
    tr.delete_quietly(path)
    assert not os.path.exists(path)
