"""Speech Quality & Fluency Analysis Service."""
from typing import List, Dict, Any, Optional
import config
from modules import speech_quality, speaker_analysis

class SpeechQualityService:
    @staticmethod
    def analyze_speaker_speech(segments: List[Dict[str, Any]], speaker: str, slot_seconds: Optional[int] = None, fixed_slots: bool = False) -> Dict[str, Any]:
        """Calculates WPM, filler word frequency, pauses, and the Speech Fluency Indicator."""
        clean = speaker_analysis.clean_segments(segments)
        turns = speaker_analysis.merge_turns(clean)
        return speech_quality.speaker_speech_stats(clean, turns, speaker, slot_seconds, fixed_slots)

    @staticmethod
    def analyze_all_speakers(segments: List[Dict[str, Any]], slot_seconds: Optional[int] = None, fixed_slots: bool = False) -> Dict[str, Any]:
        """Runs speech quality analysis across all speakers in the discussion."""
        clean = speaker_analysis.clean_segments(segments)
        turns = speaker_analysis.merge_turns(clean)
        speakers = sorted(list(set(t["speaker"] for t in turns if t["speaker"])))
        results = {}
        for spk in speakers:
            results[spk] = speech_quality.speaker_speech_stats(clean, turns, spk, slot_seconds, fixed_slots)
        return {
            "speakers": results,
            "configured_wpm_range": config.WPM_RANGE,
            "fluency_weights": config.FLUENCY_WEIGHTS
        }
