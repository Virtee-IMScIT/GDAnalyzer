"""Which analyses are AVAILABLE, OPTIONAL (extra install) or NOT AVAILABLE right now."""
import importlib.util

from modules import sentiment, visual_analysis

AVAILABLE, OPTIONAL, NOT_AVAILABLE = "Available", "Optional", "Not available"


def _has(name):
    return importlib.util.find_spec(name) is not None


def feature_status():
    """List of (feature, status, note). Status is one of AVAILABLE / OPTIONAL / NOT_AVAILABLE."""
    v = visual_analysis.availability()
    rows = [
        ("Transcript / audio-text analysis", AVAILABLE, "Participation, relevance, structure, speech and content indicators."),
        ("Speech-to-text (Faster-Whisper)", AVAILABLE if _has("faster_whisper") else NOT_AVAILABLE,
         "Needs `pip install faster-whisper`; the model downloads on first use." if not _has("faster_whisper")
         else "Model downloads on first use."),
        ("Topic relevance (Sentence Transformers)", AVAILABLE if _has("sentence_transformers") else NOT_AVAILABLE,
         "Needs `pip install sentence-transformers`." if not _has("sentence_transformers") else "Model downloads on first use."),
        ("Text tone (VADER)", AVAILABLE if sentiment.is_available() else NOT_AVAILABLE,
         "" if sentiment.is_available() else "Needs `pip install vaderSentiment`."),
        ("Speaker diarization (pyannote)", OPTIONAL if not _has("pyannote") else AVAILABLE,
         "Optional; manual labels or a prepared transcript always work."),
        ("Video: face visibility, camera-facing, head movement (OpenCV)", OPTIONAL if not v["opencv"] else AVAILABLE,
         "Optional; `pip install opencv-python-headless`." if not v["opencv"] else "Experimental."),
        ("Video: hand movement, posture (MediaPipe)",
         AVAILABLE if v["mediapipe"] and (v["hand_model"] or v["pose_model"]) else OPTIONAL,
         "Optional and experimental; needs `pip install mediapipe` plus downloaded model files (see README)."),
        ("Video: facial-expression indicator (DeepFace)", AVAILABLE if v["deepface"] else OPTIONAL,
         "Optional and experimental; `pip install deepface` (large download)."),
    ]
    return rows
