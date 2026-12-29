"""Module 2 - Speech-to-text with Faster-Whisper.

Returns a list of *segments*: {"start": float, "end": float, "text": str, "speaker": str}.
Speaker is always UNKNOWN_SPEAKER here; speaker_analysis.py assigns names later.
"""
import logging
import os
import tempfile
from pathlib import Path

import config

logger = logging.getLogger(__name__)


class InvalidUploadError(ValueError):
    """The uploaded file is empty, too large or has an unsupported extension."""


class TranscriptionError(RuntimeError):
    """Transcription failed for a technical reason."""


class EmptyTranscriptError(TranscriptionError):
    """Audio was processed but no speech was detected."""


def validate_upload(filename, size_bytes):
    """Raise InvalidUploadError with a friendly message if the file is not usable."""
    if not filename:
        raise InvalidUploadError("No file name was provided.")
    ext = Path(filename).suffix.lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        allowed = ", ".join(config.ALLOWED_EXTENSIONS)
        raise InvalidUploadError(f"Unsupported file type '{ext or 'none'}'. Supported types: {allowed}.")
    if not size_bytes:
        raise InvalidUploadError("The uploaded file is empty.")
    if size_bytes > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise InvalidUploadError(f"File is larger than {config.MAX_UPLOAD_MB} MB.")


def save_upload_to_temp(data, filename):
    """Write uploaded bytes to a temporary file and return its path. Caller must delete it."""
    validate_upload(filename, len(data))
    suffix = Path(filename).suffix.lower()
    fd, path = tempfile.mkstemp(suffix=suffix, prefix="gd_upload_")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def delete_quietly(path):
    """Try to remove a temp file. Returns True if it is gone, False if deletion failed (caller should say so)."""
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return True
    except OSError:
        logger.warning("Could not delete temporary file %s", path)
        return False


def load_model(model_size=None):
    """Load a Faster-Whisper model. The first use of each size downloads it (needs internet once)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise TranscriptionError("faster-whisper is not installed. Run: pip install -r requirements.txt") from exc
    size = model_size or config.WHISPER_MODEL_SIZE
    try:
        return WhisperModel(size, device=config.WHISPER_DEVICE, compute_type=config.WHISPER_COMPUTE_TYPE)
    except Exception as exc:  # download failure, no internet, disk full, bad device ...
        logger.exception("Could not load Whisper model %s", size)
        raise TranscriptionError(
            f"The speech model '{size}' could not be loaded. The first use downloads it, so check your "
            f"internet connection and free disk space, then try again. ({type(exc).__name__})") from exc


def transcribe_audio(path, model=None, language=None, on_progress=None):
    """Transcribe an audio file into timestamped segments.

    on_progress: optional callable(fraction between 0 and 1).
    """
    try:
        model = model or load_model()
        raw_segments, info = model.transcribe(path, language=language, vad_filter=True)
        total = float(getattr(info, "duration", 0) or 0)
        segments = []
        for seg in raw_segments:  # generator: transcription happens while iterating
            text = (seg.text or "").strip()
            if text:
                segments.append({
                    "start": float(seg.start), "end": float(seg.end),
                    "text": text, "speaker": config.UNKNOWN_SPEAKER, "timing": "measured",
                })
            if on_progress and total:
                on_progress(min(float(seg.end) / total, 1.0))
    except TranscriptionError:
        raise
    except Exception as exc:  # decoding errors, corrupt files, out-of-memory ...
        logger.exception("Transcription failed for %s", path)
        raise TranscriptionError(f"Could not transcribe this file. It may be corrupted or in an unsupported "
                                 f"encoding. ({type(exc).__name__}: {exc})") from exc

    if not segments:
        raise EmptyTranscriptError("No speech was detected. Check the recording or try a clearer file.")
    return segments
