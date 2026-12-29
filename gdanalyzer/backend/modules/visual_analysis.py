"""OPTIONAL, EXPERIMENTAL video indicators. Audio-only analysis never depends on this module.

Pipeline: video -> frame sampling (one frame per interval, never every frame) -> face detection (OpenCV Haar
cascades) -> per-frame measurements -> summaries for the whole video or for each speaker's turn windows.

Indicators (all approximate, none are psychological measurements):
  * Face visibility          share of sampled frames with a detectable face (frontal or profile)
  * Camera-Facing Indicator  share of sampled frames where a near-frontal face is detected
  * Head Movement Indicator  vertical face-box movement events per minute (limited by the sampling interval)
  * Hand Movement Indicator  OPTIONAL: needs MediaPipe + a downloaded hand-landmarker model file
  * Posture Visibility / Stability Indicator  OPTIONAL: needs MediaPipe + a downloaded pose-landmarker model file
  * Observed facial-expression indicator      OPTIONAL: needs DeepFace; not verified in this project's test environment

The video shows ONE camera view. Indicators therefore describe whoever is on camera; they can be attributed to a
named participant, or to each speaker's speaking turns if you tell the app the camera follows the speaker.
Lighting, camera angle, glasses, occlusion and several faces in view all reduce reliability; warnings are produced
instead of confident-looking numbers when that happens.
"""
import importlib.util
import logging
import math
import time
from pathlib import Path

import config

logger = logging.getLogger(__name__)

VISUAL_DISCLAIMER = ("These indicators are automated estimates for practice and demonstration. They are not "
                     "psychological assessments, hiring decisions, or definitive measures of ability. Visual "
                     "analysis is approximate and much less reliable than transcript statistics.")


VIDEO_VIEW_NOTE = ("Visual indicators describe the visible camera view and may be associated with speaker turns only "
                   "when the user explicitly chooses that workflow. They cannot reliably identify which participant is "
                   "speaking unless the user explicitly provides that association; the app does not match faces to "
                   "speakers.")


class VisualUnavailable(RuntimeError):
    """A required optional dependency is missing."""


class VisualError(RuntimeError):
    """The video could not be opened or read."""


def is_video_file(filename):
    """True for extensions in config.VIDEO_EXTENSIONS."""
    return Path(str(filename or "")).suffix.lower() in config.VIDEO_EXTENSIONS


def availability():
    """What the optional visual features can use right now: {name: bool}."""
    has = lambda name: importlib.util.find_spec(name) is not None
    return {"opencv": has("cv2"), "mediapipe": has("mediapipe"), "deepface": has("deepface"),
            "hand_model": Path(config.MEDIAPIPE_HAND_MODEL).exists(),
            "pose_model": Path(config.MEDIAPIPE_POSE_MODEL).exists()}


def _load_cv2():
    try:
        import cv2
        return cv2
    except ImportError as exc:
        raise VisualUnavailable("This optional analysis is unavailable because the required dependency (OpenCV) "
                                "is not installed. Run: pip install opencv-python-headless") from exc


# ------------------------------------------------------------ optional landmarks
class _Landmarks:
    """MediaPipe Tasks hand and pose landmarkers, created only if the package AND model files exist."""

    def __init__(self):
        self.hand = self.pose = None
        self.problems = []
        avail = availability()
        if not avail["mediapipe"]:
            self.problems.append("Hand/posture indicators unavailable: MediaPipe is not installed (optional).")
            return
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
        self._mp = mp
        for name, path, cls, opts in (
                ("hand", config.MEDIAPIPE_HAND_MODEL, vision.HandLandmarker, vision.HandLandmarkerOptions),
                ("pose", config.MEDIAPIPE_POSE_MODEL, vision.PoseLandmarker, vision.PoseLandmarkerOptions)):
            if not Path(path).exists():
                self.problems.append(f"{name.capitalize()} indicator unavailable: model file not found at {path} "
                                     "(see README 'Optional: MediaPipe models').")
                continue
            try:
                options = opts(base_options=mp_python.BaseOptions(model_asset_path=str(path)),
                               running_mode=vision.RunningMode.IMAGE)
                setattr(self, name, cls.create_from_options(options))
            except Exception as exc:  # corrupt model file, incompatible version ...
                logger.exception("Could not start MediaPipe %s landmarker", name)
                self.problems.append(f"{name.capitalize()} indicator unavailable: model could not be loaded "
                                     f"({type(exc).__name__}).")

    @property
    def active(self):
        return self.hand is not None or self.pose is not None

    def run(self, rgb):
        out = {}
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        if self.hand is not None:
            result = self.hand.detect(image)
            out["wrists"] = [(lm[0].x, lm[0].y) for lm in result.hand_landmarks]
        if self.pose is not None:
            result = self.pose.detect(image)
            if result.pose_landmarks:
                lm = result.pose_landmarks[0]
                out["shoulders"] = ((lm[11].x, lm[11].y, getattr(lm[11], "visibility", 1.0)),
                                    (lm[12].x, lm[12].y, getattr(lm[12], "visibility", 1.0)))
            else:
                out["shoulders"] = None
        return out


def _deepface_emotion(frame):
    """Dominant expression label from DeepFace for one frame, or None."""
    try:
        from deepface import DeepFace
        result = DeepFace.analyze(frame, actions=["emotion"], enforce_detection=False, silent=True)
        result = result[0] if isinstance(result, list) else result
        return str(result["dominant_emotion"])
    except Exception:
        logger.warning("DeepFace expression analysis failed for a frame", exc_info=True)
        return None


# --------------------------------------------------------------- frame analysis
def _analyze_frame(cv2, frame, t, cascades, landmarks=None, use_expression=False, expression_count=0):
    h, w = frame.shape[:2]
    if w > config.VIDEO_MAX_FRAME_WIDTH:
        scale = config.VIDEO_MAX_FRAME_WIDTH / w
        frame = cv2.resize(frame, (config.VIDEO_MAX_FRAME_WIDTH, int(h * scale)))
        h, w = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    luma = float(gray.mean())
    min_size = (max(24, w // 14), max(24, h // 14))
    frontal = cascades["frontal"].detectMultiScale(gray, 1.1, 5, minSize=min_size)
    profile = ()
    if len(frontal) == 0:
        profile = cascades["profile"].detectMultiScale(gray, 1.1, 5, minSize=min_size)
        if len(profile) == 0:
            profile = cascades["profile"].detectMultiScale(cv2.flip(gray, 1), 1.1, 5, minSize=min_size)
    faces = frontal if len(frontal) else profile
    sample = {"t": float(t), "luma": luma, "faces": int(len(faces)), "frontal": bool(len(frontal)), "face": None}
    if len(faces):
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        sample["face"] = ((x + fw / 2) / w, (y + fh / 2) / h, fw / w, fh / h)
    if landmarks is not None and landmarks.active:
        try:
            sample.update(landmarks.run(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        except Exception:
            logger.warning("MediaPipe landmark detection failed for a frame", exc_info=True)
    if use_expression and sample["frontal"] and expression_count < config.EXPRESSION_MAX_FRAMES:
        sample["expression"] = _deepface_emotion(frame)
    return sample


def analyze_video(path, interval=None, max_seconds=None, max_processing_seconds=None, on_progress=None,
                  use_landmarks=True, use_expression=False):
    """Sample frames from a video and measure faces. Never reads every frame.

    Raises VisualUnavailable (OpenCV missing) or VisualError (cannot open/read). Stops early, keeping what was
    measured, if it exceeds the time limit. Returns {"samples", "interval", "warnings", ...}.
    """
    cv2 = _load_cv2()
    interval = config.VIDEO_FRAME_INTERVAL_SECONDS if interval is None else interval
    max_seconds = config.VIDEO_MAX_SECONDS if max_seconds is None else max_seconds
    max_processing = config.VIDEO_MAX_PROCESSING_SECONDS if max_processing_seconds is None else max_processing_seconds
    if interval <= 0:
        raise ValueError("Frame interval must be greater than zero.")
    path = str(path)
    if not Path(path).exists() or Path(path).stat().st_size == 0:
        raise VisualError("The video file is missing or empty.")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        cap.release()
        raise VisualError("This video could not be opened. It may be corrupted or use an unsupported codec.")
    cascades = {"frontal": cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"),
                "profile": cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")}
    if cascades["frontal"].empty() or cascades["profile"].empty():
        cap.release()
        raise VisualError("OpenCV's face-detection data files could not be loaded.")

    warnings = []
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps != fps or fps <= 0 or fps > 240:
        fps = 25.0
        warnings.append("The video's frame rate could not be read; 25 fps was assumed, so timings may be off.")
    frames_total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    video_seconds = frames_total / fps if frames_total and frames_total > 0 else None
    landmarks = _Landmarks() if use_landmarks else None
    if landmarks is not None:
        warnings += landmarks.problems
    if use_expression and not availability()["deepface"]:
        warnings.append("Expression indicator unavailable: the optional DeepFace package is not installed.")
        use_expression = False
    step = max(1, int(round(interval * fps)))
    samples, idx, truncated, stopped_early, expressions = [], 0, False, False, 0
    started = time.monotonic()
    try:
        while True:
            if not cap.grab():
                break
            t = idx / fps
            if t > max_seconds:
                truncated = True
                break
            if idx % step == 0:
                ok, frame = cap.retrieve()
                if ok and frame is not None:
                    s = _analyze_frame(cv2, frame, t, cascades, landmarks, use_expression, expressions)
                    expressions += 1 if s.get("expression") else 0
                    samples.append(s)
                    if on_progress:
                        total = min(video_seconds or max_seconds, max_seconds)
                        on_progress(min(t / total, 1.0) if total else 0.0)
            idx += 1
            if time.monotonic() - started > max_processing:
                stopped_early = True
                break
    finally:
        cap.release()
    if not samples:
        raise VisualError("No video frames could be read from this file.")
    analysed = samples[-1]["t"] + interval
    if truncated:
        warnings.append(f"Only the first {max_seconds} s of the video were analysed (configurable limit).")
    if stopped_early:
        warnings.append(f"Processing stopped after {max_processing} s; indicators use only the first "
                        f"{analysed:.0f} s of the video.")
    if analysed < config.VIDEO_MIN_SECONDS:
        warnings.append(f"The video is very short (under {config.VIDEO_MIN_SECONDS} s); indicators are unreliable.")
    return {"status": "ok", "samples": samples, "interval": float(interval), "warnings": warnings,
            "video_seconds": video_seconds, "analysed_seconds": float(analysed), "truncated": truncated,
            "stopped_early": stopped_early,
            "capabilities": {"face": True, "hands": bool(landmarks and landmarks.hand),
                             "posture": bool(landmarks and landmarks.pose),
                             "expression": any("expression" in s for s in samples)}}


# --------------------------------------------------------------------- summaries
def _movement_level(per_minute):
    low, high = config.MOVEMENT_LEVEL_RANGE_PER_MIN
    if per_minute is None:
        return "unavailable"
    if per_minute < low:
        return "low detected movement"
    if per_minute <= high:
        return "moderate detected movement"
    return "high detected movement"


def _pairs(samples, interval):
    """Consecutive sample pairs that are really adjacent in time."""
    return [(a, b) for a, b in zip(samples, samples[1:]) if b["t"] - a["t"] <= interval * 1.5]


def head_movement(samples, interval):
    """Vertical face-box movement events (direction reversals, each side >= HEAD_MOVE_MIN_FRACTION of face height)."""
    with_face = [s for s in samples if s.get("face")]
    shifts = []
    for a, b in _pairs(with_face, interval):
        fh = (a["face"][3] + b["face"][3]) / 2
        shifts.append((b["face"][1] - a["face"][1]) / fh if fh else 0.0)
    events = sum(1 for d1, d2 in zip(shifts, shifts[1:])
                 if abs(d1) >= config.HEAD_MOVE_MIN_FRACTION and abs(d2) >= config.HEAD_MOVE_MIN_FRACTION
                 and d1 * d2 < 0)
    minutes = len(samples) * interval / 60
    per_minute = events / minutes if minutes and len(shifts) >= 2 else None
    return {"events": events, "per_minute": per_minute, "level": _movement_level(per_minute),
            "note": "Limited by the sampling interval; fast nodding between samples is not seen."}


def hand_movement(samples, interval):
    """Frames with detected hand movement / frames with visible hands. None when no landmark data exists."""
    if not any("wrists" in s for s in samples):
        return None
    visible = [s for s in samples if s.get("wrists")]
    pairs = [(a, b) for a, b in _pairs(samples, interval) if a.get("wrists") and b.get("wrists")]
    moved = 0
    for a, b in pairs:
        (x1, y1), (x2, y2) = a["wrists"][0], b["wrists"][0]
        moved += math.hypot(x2 - x1, y2 - y1) >= config.HAND_MOVE_THRESHOLD
    return {"frames_with_hands_pct": len(visible) / len(samples) * 100,
            "movement_ratio_pct": (moved / len(pairs) * 100) if pairs else None,
            "level": _movement_level(moved / (len(samples) * interval / 60) if pairs else None)}


def posture(samples):
    """Shoulder visibility and shoulder-line tilt stability. None when no pose data exists."""
    if not any("shoulders" in s for s in samples):
        return None
    angles = []
    for s in samples:
        sh = s.get("shoulders")
        if sh and min(sh[0][2], sh[1][2]) >= 0.5:
            angles.append(math.degrees(math.atan2(sh[1][1] - sh[0][1], sh[1][0] - sh[0][0])))
    mean = sum(angles) / len(angles) if angles else None
    std = (sum((a - mean) ** 2 for a in angles) / len(angles)) ** 0.5 if angles else None
    return {"shoulders_visible_pct": len(angles) / len(samples) * 100, "tilt_std_degrees": std}


def expression_distribution(samples):
    """Observed facial-expression indicator: share of classified frames per label (None if none)."""
    labels = [s["expression"] for s in samples if s.get("expression")]
    if not labels:
        return None
    return {"n": len(labels), **{lab: labels.count(lab) / len(labels) * 100 for lab in sorted(set(labels))}}


def summarize_samples(samples, interval):
    """Indicators for a set of sampled frames, with warnings instead of misleading numbers."""
    n = len(samples)
    if n == 0:
        return {"frames": 0, "reliable": False, "warnings": ["No video frames fall in this speaker's turns."]}
    pct = lambda cond: sum(1 for s in samples if cond(s)) / n * 100
    face_pct = pct(lambda s: s["faces"] >= 1)
    multi_pct = pct(lambda s: s["faces"] >= 2)
    bad_light = pct(lambda s: s["luma"] < config.LOW_LIGHT_LUMA or s["luma"] > config.HIGH_LIGHT_LUMA)
    warnings = []
    if n < 5:
        warnings.append(f"Only {n} sampled frame(s): too few for reliable indicators.")
    if face_pct < config.FACE_MIN_VISIBLE_PCT:
        warnings.append(f"A face was found in only {face_pct:.0f}% of frames; the other indicators are unreliable.")
    if multi_pct >= config.MULTI_FACE_WARNING_PCT:
        warnings.append(f"Several faces were visible in {multi_pct:.0f}% of frames; indicators may mix different people.")
    if bad_light >= config.BAD_LIGHT_WARNING_PCT:
        warnings.append(f"Lighting was very dark or very bright in {bad_light:.0f}% of frames; detection may be unreliable.")
    reliable = n >= 5 and face_pct >= config.FACE_MIN_VISIBLE_PCT
    return {"frames": n, "face_visibility_pct": face_pct, "camera_facing_pct": pct(lambda s: s["frontal"]),
            "multiple_faces_pct": multi_pct, "poor_lighting_pct": bad_light,
            "head_movement": head_movement(samples, interval), "hand_movement": hand_movement(samples, interval),
            "posture": posture(samples), "expression": expression_distribution(samples),
            "reliable": reliable, "warnings": warnings}


def attribute(raw, turns, mode="whole", participant=None):
    """Turn raw samples into {group label: summary}.

    mode "whole":          one summary, labelled with `participant` (the person the camera shows) or "Whole video".
    mode "speaker_turns":  one summary per labelled speaker from frames inside that speaker's turns. This assumes
                           the camera follows whoever is speaking and that video and audio timelines match.
    """
    import config as cfg
    samples, interval = raw["samples"], raw["interval"]
    if mode == "speaker_turns":
        groups = {}
        for spk in sorted({t["speaker"] for t in turns if t["speaker"] != cfg.UNKNOWN_SPEAKER}):
            windows = [(t["start"], t["end"]) for t in turns
                       if t["speaker"] == spk and t["start"] is not None and t["end"] is not None]
            if windows:         # speakers without any timestamped turn cannot be matched to frames
                groups[spk] = summarize_samples([s for s in samples if any(a <= s["t"] <= b for a, b in windows)],
                                                interval)
        if groups:
            return groups
        mode = "whole"          # no labelled speakers with timestamps: fall back honestly
    label = (participant or "").strip() or "Whole video"
    return {label: summarize_samples(samples, interval)}
