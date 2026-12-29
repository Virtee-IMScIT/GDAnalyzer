"""End-to-end 'demo' scenarios through the real Streamlit app. Whisper is replaced by a fake model (the real model
cannot be downloaded in the test environment) but everything else - including OpenCV on a real mp4 file built from a
real face photo - runs for real. The video is NOT a consented recording of a person; it is a public sample photo."""
import sys

import pytest

import config
from modules import transcription as tr
from tests.test_app_workflow import FakeModel, box, button, go, new_app, texts


@pytest.fixture
def face_mp4(tmp_path):
    cv2 = pytest.importorskip("cv2")
    pytest.importorskip("numpy")
    skdata = pytest.importorskip("skimage.data")
    face = cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)
    path = tmp_path / "demo.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (512, 512))
    for _ in range(150):                                            # 15 s
        writer.write(face)
    writer.release()
    return path.read_bytes()


def upload_and_transcribe(monkeypatch, name, data, video=True):
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel("ok"))
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value((name, data, "video/mp4")).run()
    if video:
        box(at, "Also run optional visual").set_value(True).run()
        box(at, "Everyone visible").set_value(True).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    return at


def analyse(at, topic="Will AI replace human jobs?"):
    at.text_input[0].set_value(topic)
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    return at


def test_demo3_real_mp4_through_the_ui_with_real_opencv(monkeypatch, face_mp4):
    at = upload_and_transcribe(monkeypatch, "talk.mp4", face_mp4)
    assert not at.exception and not at.error
    raw = at.session_state["visual_raw"]
    assert raw["status"] == "ok" and len(raw["samples"]) >= 14                  # one frame per second of a 15 s video
    analyse(at)
    assert not at.exception and not at.error
    vis = at.session_state["result"]["visual"]
    group = vis["groups"]["Whole video"]
    assert group["face_visibility_pct"] == 100 and group["camera_facing_pct"] == 100 and group["reliable"]
    assert "visual" not in {k for s in at.session_state["result"]["scores"].values() for k in s}   # never scored
    go(at, "Participant Report")
    t = texts(at)
    assert not at.exception
    assert "Visual indicators (optional, experimental)" in t and "cannot reliably identify which participant" in t
    assert "These indicators are automated estimates for practice and demonstration" in t


def test_demo3_camera_follows_speaker_requires_explicit_choice(monkeypatch, face_mp4):
    at = upload_and_transcribe(monkeypatch, "talk.mp4", face_mp4)
    analyse(at)                                                                 # default choice
    assert at.session_state["result"]["visual"]["mode"] == "whole"
    [r for r in at.radio if r.label == "Attribute the video indicators to"][0].set_value("Camera follows the speaker").run()
    button(at, "Run analysis").click().run()
    assert at.session_state["result"]["visual"]["mode"] == "speaker_turns"


def test_demo4_corrupt_video_is_handled_by_real_opencv_code(monkeypatch):
    pytest.importorskip("cv2")
    at = upload_and_transcribe(monkeypatch, "broken.mp4", b"this is definitely not a video" * 100)
    assert not at.exception and "Traceback" not in texts(at)
    assert any("Visual analysis was skipped" in w.value for w in at.warning)
    assert at.session_state["segments"]                                         # audio analysis still available
    analyse(at)
    assert not at.exception and not at.error


def test_demo4_empty_audio_gives_a_readable_message(monkeypatch):
    # (Unsupported extensions such as .txt are rejected by Streamlit's own uploader before our code runs;
    #  our validate_upload for them is covered in test_transcription.)
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel("ok"))
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("empty.wav", b"", "audio/wav")).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    assert not at.exception and any("empty" in e.value.lower() for e in at.error)


def test_demo4_invalid_topic_gives_a_readable_message():
    at = go(new_app(), "Analyze Discussion")
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    at.text_input[0].set_value("   ")
    button(at, "Run analysis").click().run()
    assert not at.exception and any("topic" in e.value.lower() for e in at.error)


def test_demo5_unlabelled_speaker_input_stays_unlabelled(monkeypatch):
    monkeypatch.setattr(tr, "load_model", lambda size=None: FakeModel("ok"))
    at = go(new_app(), "Analyze Discussion")
    at.file_uploader[0].set_value(("talk.wav", b"RIFFfake", "audio/wav")).run()
    box(at, "I confirm").set_value(True).run()
    button(at, "Transcribe").click().run()
    analyse(at)
    res = at.session_state["result"]
    assert list(res["scores"]) == [config.UNKNOWN_SPEAKER]
    assert res["scores"][config.UNKNOWN_SPEAKER]["participation"] is None
    go(at, "Participant Report")
    assert "Participant comparison unavailable" in texts(at) and not at.exception


def test_demo6_opencv_missing_through_the_real_code_path(monkeypatch, face_mp4):
    monkeypatch.setitem(sys.modules, "cv2", None)                               # import cv2 now fails
    at = upload_and_transcribe(monkeypatch, "talk.mp4", face_mp4)
    assert not at.exception
    assert any("required dependency (OpenCV) is not installed" in w.value for w in at.warning)
    assert at.session_state["visual_raw"]["status"] == "unavailable" and at.session_state["segments"]
    analyse(at)
    go(at, "Participant Report")
    assert not at.exception and "Visual analysis was not performed" in texts(at)
    home = go(at, "Home")
    assert not home.exception


def test_demo1_prepared_labelled_transcript_full_run():
    at = go(new_app(), "Analyze Discussion")
    [r for r in at.radio if r.label == "Input"][0].set_value("Paste labelled transcript").run()
    box(at, "I confirm").set_value(True).run()
    at.text_input[0].set_value("Will AI replace human jobs?")
    text = ("[00:00] Priya: I think, um, AI will change many jobs because automation grows quickly in factories.\n"
            "[00:25] Rahul: However, new jobs such as data analysts will appear, for example in healthcare.\n"
            "[00:50] Priya: That is true, but workers need retraining so they can move into those new roles.")
    at.text_area[0].set_value(text).run()
    button(at, "Load transcript").click().run()
    analyse(at)
    res = at.session_state["result"]
    assert set(res["scores"]) == {"Priya", "Rahul"} and not at.error
    assert res["indicators"]["Priya"]["speech"]["timing_basis"] == "estimated"
    assert res["indicators"]["Priya"]["speech"]["pauses"]["available"] is False
    assert res["indicators"]["Priya"]["speech"]["fillers"]["count"] == 1
    go(at, "Participant Report")
    assert not at.exception and len(at.get("download_button")) == 2
