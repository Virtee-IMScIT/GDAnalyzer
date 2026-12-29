"""Optional video module: real OpenCV face detection on synthetic videos built from a real face photo
(scikit-image's astronaut image), plus pure-function tests for the landmark-based indicators.

The MediaPipe hand/pose and DeepFace paths cannot be exercised for real here (no bundled models / not installed);
their summary maths and graceful-failure paths are tested, their live detection is NOT.
"""
import pytest

import config
from modules import pipeline, report
from modules import visual_analysis as va

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")
skdata = pytest.importorskip("skimage.data")


@pytest.fixture(scope="module")
def face():
    return cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)


def write_video(frames, tmp_path, name="v.mp4", fps=10):
    path = str(tmp_path / name)
    h, w = frames[0].shape[:2]
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    for f in frames:
        writer.write(f)
    writer.release()
    return path


def summary(path, **kw):
    raw = va.analyze_video(path, **kw)
    return raw, va.summarize_samples(raw["samples"], raw["interval"])


# ------------------------------------------------------------- real detection
def test_face_detected_in_every_frame_of_static_video(face, tmp_path):
    raw, s = summary(write_video([face] * 120, tmp_path))
    assert raw["status"] == "ok" and len(raw["samples"]) == 12            # 12 s at one frame per second
    assert s["face_visibility_pct"] == 100 and s["camera_facing_pct"] == 100
    assert s["reliable"] and s["head_movement"]["level"] == "low detected movement"
    assert s["hand_movement"] is None and s["posture"] is None            # no landmark data -> not invented
    assert s["expression"] is None


def test_no_face_gives_warning_not_numbers(tmp_path):
    raw, s = summary(write_video([np.full((240, 320, 3), 128, np.uint8)] * 120, tmp_path))
    assert s["face_visibility_pct"] == 0 and s["reliable"] is False
    assert any("unreliable" in w for w in s["warnings"])


def test_multiple_faces_trigger_warning(face, tmp_path):
    two = np.hstack([face, face])
    raw, s = summary(write_video([two] * 120, tmp_path))
    assert s["multiple_faces_pct"] >= config.MULTI_FACE_WARNING_PCT
    assert any("Several faces" in w for w in s["warnings"])


def test_vertical_head_movement_is_detected(face, tmp_path):
    frames = []
    for i in range(120):
        shift = 30 if (i // 10) % 2 == 0 else -30
        frames.append(cv2.warpAffine(face, np.float32([[1, 0, 0], [0, 1, shift]]), (512, 512)))
    raw, s = summary(write_video(frames, tmp_path))
    assert s["head_movement"]["events"] >= 4 and s["head_movement"]["level"] == "high detected movement"


def test_dark_frames_trigger_lighting_warning(face, tmp_path):
    dark = (face * 0.05).astype(np.uint8)
    raw, s = summary(write_video([dark] * 120, tmp_path))
    assert s["poor_lighting_pct"] == 100 and any("Lighting" in w for w in s["warnings"])


def test_short_video_warns(face, tmp_path):
    raw = va.analyze_video(write_video([face] * 20, tmp_path))
    assert any("very short" in w for w in raw["warnings"])
    assert any("too few" in w for w in va.summarize_samples(raw["samples"], raw["interval"])["warnings"])


def test_frame_sampling_not_every_frame(face, tmp_path):
    path = write_video([face] * 100, tmp_path)                            # 100 frames
    assert len(va.analyze_video(path, interval=1.0)["samples"]) == 10
    assert len(va.analyze_video(path, interval=0.5)["samples"]) == 20


def test_max_seconds_truncates(face, tmp_path):
    raw = va.analyze_video(write_video([face] * 200, tmp_path), max_seconds=5)
    assert raw["truncated"] and any("Only the first 5 s" in w for w in raw["warnings"])
    assert len(raw["samples"]) <= 6


def test_processing_time_limit_keeps_partial_results(face, tmp_path):
    raw = va.analyze_video(write_video([face] * 200, tmp_path), max_processing_seconds=0)
    assert raw["stopped_early"] and raw["samples"] and any("stopped after" in w for w in raw["warnings"])


def test_progress_callback_called(face, tmp_path):
    seen = []
    va.analyze_video(write_video([face] * 50, tmp_path), on_progress=seen.append)
    assert seen and all(0 <= f <= 1 for f in seen)


# ------------------------------------------------------------ failure paths
def test_missing_empty_and_corrupt_video(tmp_path):
    with pytest.raises(va.VisualError):
        va.analyze_video(str(tmp_path / "nope.mp4"))
    empty = tmp_path / "empty.mp4"
    empty.write_bytes(b"")
    with pytest.raises(va.VisualError, match="empty"):
        va.analyze_video(str(empty))
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"this is not a video" * 50)
    with pytest.raises(va.VisualError):
        va.analyze_video(str(bad))


def test_invalid_interval_rejected(face, tmp_path):
    with pytest.raises(ValueError):
        va.analyze_video(write_video([face] * 20, tmp_path), interval=0)


def test_opencv_missing_is_reported_as_unavailable(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "cv2", None)
    with pytest.raises(va.VisualUnavailable, match="not installed"):
        va.analyze_video("whatever.mp4")


def test_mediapipe_missing_or_models_missing_degrades_gracefully(face, tmp_path, monkeypatch):
    monkeypatch.setattr(va, "availability", lambda: {"opencv": True, "mediapipe": False, "deepface": False,
                                                    "hand_model": False, "pose_model": False})
    raw = va.analyze_video(write_video([face] * 30, tmp_path))
    assert raw["status"] == "ok" and not raw["capabilities"]["hands"] and not raw["capabilities"]["posture"]
    assert any("MediaPipe is not installed" in w for w in raw["warnings"])


def test_missing_model_files_reported(face, tmp_path, monkeypatch):
    pytest.importorskip("mediapipe")
    monkeypatch.setattr(config, "MEDIAPIPE_HAND_MODEL", tmp_path / "none_hand.task")
    monkeypatch.setattr(config, "MEDIAPIPE_POSE_MODEL", tmp_path / "none_pose.task")
    raw = va.analyze_video(write_video([face] * 30, tmp_path))
    assert any("model file not found" in w for w in raw["warnings"])


def test_is_video_file():
    assert va.is_video_file("a.MP4") and va.is_video_file("b.webm")
    assert not va.is_video_file("a.wav") and not va.is_video_file(None)


# ------------------------------------------------- pure indicator maths
def S(t, **kw):
    base = {"t": t, "luma": 128, "faces": 1, "frontal": True, "face": (0.5, 0.5, 0.2, 0.2)}
    base.update(kw)
    return base


def test_hand_movement_ratio_from_landmark_samples():
    samples = [S(0, wrists=[(0.1, 0.1)]), S(1, wrists=[(0.5, 0.5)]), S(2, wrists=[(0.5, 0.5)]), S(3, wrists=[])]
    hm = va.hand_movement(samples, 1.0)
    assert hm["frames_with_hands_pct"] == 75 and hm["movement_ratio_pct"] == 50
    assert va.hand_movement([S(0), S(1)], 1.0) is None                    # no landmark data at all


def test_posture_from_shoulders():
    level = ((0.4, 0.5, 0.9), (0.6, 0.5, 0.9))
    tilted = ((0.4, 0.5, 0.9), (0.6, 0.6, 0.9))
    p = va.posture([S(0, shoulders=level), S(1, shoulders=level), S(2, shoulders=tilted), S(3, shoulders=None)])
    assert p["shoulders_visible_pct"] == 75 and p["tilt_std_degrees"] > 0
    assert va.posture([S(0)]) is None


def test_expression_distribution_only_from_labelled_frames():
    d = va.expression_distribution([S(0, expression="neutral"), S(1, expression="happy"), S(2, expression="neutral"), S(3)])
    assert d["n"] == 3 and d["neutral"] == pytest.approx(66.67, abs=0.1)
    assert va.expression_distribution([S(0)]) is None


def test_summary_of_no_frames_is_unreliable():
    s = va.summarize_samples([], 1.0)
    assert s["frames"] == 0 and s["reliable"] is False and s["warnings"]


def test_wording_has_no_psychological_claims():
    text = (va.VISUAL_DISCLAIMER + va.__doc__).lower()
    for banned in ("you are nervous", "you are confident", "you are stressed", "detected your"):
        assert banned not in text
    assert "not psychological assessments" in text


# --------------------------------------------------------------- attribution
def make_raw(n=20):
    return {"status": "ok", "interval": 1.0, "warnings": [], "samples": [S(float(i)) for i in range(n)]}


def test_attribute_whole_video_with_and_without_name():
    raw = make_raw()
    assert list(va.attribute(raw, [], "whole")) == ["Whole video"]
    assert list(va.attribute(raw, [], "whole", " Asha ")) == ["Asha"]


def test_attribute_by_speaker_turn_windows():
    raw = make_raw()
    turns = [{"speaker": "A", "start": 0, "end": 6}, {"speaker": "B", "start": 10, "end": 14},
             {"speaker": "Unlabelled speaker", "start": 15, "end": 19}]
    g = va.attribute(raw, turns, "speaker_turns")
    assert set(g) == {"A", "B"} and g["A"]["frames"] == 7 and g["B"]["frames"] == 5


def test_attribute_falls_back_to_whole_video_without_timestamps_or_labels():
    raw = make_raw()
    g = va.attribute(raw, [{"speaker": "A", "start": None, "end": None}], "speaker_turns")
    assert list(g) == ["Whole video"] and g["Whole video"]["frames"] == 20
    assert list(va.attribute(raw, [{"speaker": "Unlabelled speaker", "start": 0, "end": 5}], "speaker_turns")) == ["Whole video"]


# ---------------------------------------------- pipeline + report integration
def test_pipeline_with_visual_results(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, visual_raw=make_raw(),
                                visual_mode="whole", visual_participant="Asha")
    assert res["visual"]["status"] == "ok" and "Asha" in res["visual"]["groups"]
    assert "visual" not in {k for sc in res["scores"].values() for k in sc}      # never part of the score


def test_pipeline_passes_through_failed_visual(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder,
                                visual_raw={"status": "unavailable", "message": "OpenCV missing"})
    assert res["visual"]["status"] == "unavailable" and res["visual"]["groups"] == {}


def test_reports_include_visual_section_with_disclaimer(segments, embedder):
    res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, visual_raw=make_raw(),
                                visual_participant="Asha")
    csv = report.to_csv_bytes(res).decode()
    assert "# VISUAL INDICATORS" in csv and "face_visibility_pct" in csv and "EXPERIMENTAL" in csv
    assert report.to_pdf_bytes(res)[:4] == b"%PDF"


def test_reports_without_video_say_so(segments, embedder):
    csv = report.to_csv_bytes(pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)).decode()
    assert "No video was analysed" in csv
