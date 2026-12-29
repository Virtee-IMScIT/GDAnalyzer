"""Scoring & Full Evaluation Pipeline Service."""
from typing import List, Dict, Any, Optional
import config
from modules import pipeline, scoring, feedback as fb
from backend.services.content_service import ContentService

class ScoringService:
    @staticmethod
    def run_full_evaluation(
        topic: str,
        segments: List[Dict[str, Any]],
        slot_seconds: Optional[int] = None,
        fixed_slots: bool = False,
        expected_participants: Optional[int] = None,
        relevant_threshold: Optional[float] = None,
        borderline_threshold: Optional[float] = None,
        weights: Optional[Dict[str, float]] = None,
        visual_raw: Optional[Dict[str, Any]] = None,
        visual_mode: str = "whole",
        visual_participant: Optional[str] = None,
        is_demo: bool = False
    ) -> Dict[str, Any]:
        """Runs all 8 AI analysis modules through the transparent pipeline and builds
        the complete evaluation result dictionary."""
        embedder = ContentService.get_embedder()
        
        result = pipeline.run_analysis(
            segments=segments,
            topic=topic,
            embedder=embedder,
            relevant_threshold=relevant_threshold,
            borderline_threshold=borderline_threshold,
            weights=weights,
            is_demo=is_demo,
            slot_seconds=slot_seconds or config.DEFAULT_SLOT_SECONDS,
            fixed_slots=fixed_slots,
            expected_participants=expected_participants,
            visual_raw=visual_raw,
            visual_mode=visual_mode,
            visual_participant=visual_participant
        )
        return result
