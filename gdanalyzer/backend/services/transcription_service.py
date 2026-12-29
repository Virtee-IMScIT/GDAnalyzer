"""FastAPI Transcription & Audio Processing Service."""
import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import config
from modules import transcription, speaker_analysis

logger = logging.getLogger("gdanalyzer.transcription_service")

class TranscriptionService:
    @staticmethod
    def transcribe(file_bytes: bytes, filename: str, model_size: Optional[str] = None) -> Dict[str, Any]:
        """Validates and transcribes uploaded audio file using Faster-Whisper.
        Returns timestamped segments and clean metadata."""
        transcription.validate_upload(filename, len(file_bytes))
        temp_path = transcription.save_upload_to_temp(file_bytes, filename)
        try:
            model = transcription.load_model(model_size or config.WHISPER_MODEL_SIZE)
            segments = transcription.transcribe_audio(temp_path, model=model)
            clean = speaker_analysis.clean_segments(segments)
            return {
                "status": "success",
                "filename": filename,
                "segments": clean,
                "segment_count": len(clean),
                "total_duration": clean[-1]["end"] if clean and clean[-1]["end"] is not None else 0.0
            }
        finally:
            transcription.delete_quietly(temp_path)

    @staticmethod
    def parse_transcript_text(text: str) -> List[Dict[str, Any]]:
        """Parses a timestamped, labelled text transcript into clean segments."""
        return speaker_analysis.parse_labelled_transcript(text)
