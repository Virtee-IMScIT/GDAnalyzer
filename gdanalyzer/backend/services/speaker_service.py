"""Speaker Identification & Turn-Tracking Service."""
from typing import List, Dict, Any, Optional
import config
from modules import speaker_analysis, participation, speech_quality

class SpeakerService:
    @staticmethod
    def process_speakers(segments: List[Dict[str, Any]], slot_seconds: Optional[int] = None, fixed_slots: bool = False) -> Dict[str, Any]:
        """Calculates speaking turns, durations, fair share ratios, and 2-minute slot utilization."""
        clean = speaker_analysis.clean_segments(segments)
        turns = speaker_analysis.merge_turns(clean)
        part_df = participation.compute_participation(turns)
        
        slot_sec = slot_seconds or config.DEFAULT_SLOT_SECONDS
        participants_data = []

        for _, row in part_df.iterrows():
            spk = row["speaker"]
            spk_dur = row.get("speaking_seconds")
            time_util = speech_quality.time_utilization(spk_dur, slot_sec, fixed_slots) if spk != config.UNKNOWN_SPEAKER else None

            participants_data.append({
                "speaker": spk,
                "turns": int(row["turns"]),
                "words": int(row["words"]),
                "speaking_seconds": float(spk_dur) if spk_dur is not None and spk_dur == spk_dur else None,
                "time_share_pct": float(row["time_share_pct"]) if "time_share_pct" in row and row["time_share_pct"] == row["time_share_pct"] else None,
                "word_share_pct": float(row["word_share_pct"]) if "word_share_pct" in row and row["word_share_pct"] == row["word_share_pct"] else None,
                "first_turn_index": int(row["first_turn_index"]) if "first_turn_index" in row else None,
                "time_utilization": time_util
            })

        return {
            "turns": turns,
            "participants": participants_data,
            "has_known_speakers": speaker_analysis.has_known_speakers(clean),
            "total_turns": len(turns),
            "slot_seconds": slot_sec
        }
