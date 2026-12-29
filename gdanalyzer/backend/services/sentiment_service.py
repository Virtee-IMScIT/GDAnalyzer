"""Sentiment and Tone Analysis Service using VADER."""
from typing import List, Dict, Any
from modules import sentiment, speaker_analysis

class SentimentService:
    @staticmethod
    def analyze_turns(segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculates positive, negative, and neutral tone distributions per speaker and sentence."""
        clean = speaker_analysis.clean_segments(segments)
        turns = speaker_analysis.merge_turns(clean)
        
        is_available = sentiment.is_available()
        if not is_available:
            return {
                "available": False,
                "error": "vaderSentiment is not available",
                "speakers": {},
                "sentence_details": []
            }

        speaker_tones = sentiment.tone_for_speakers(turns)
        analyzer = sentiment._get_analyzer()
        
        # Sentence-level breakdown
        sentence_details = []
        for turn in turns:
            spk = turn["speaker"]
            sentences = sentiment.split_sentences(turn["text"])
            for s in sentences:
                compound = float(analyzer.polarity_scores(s)["compound"])
                sentence_details.append({
                    "speaker": spk,
                    "sentence": s,
                    "compound": round(compound, 3),
                    "label": sentiment.classify_compound(compound),
                    "timestamp": turn.get("start")
                })

        return {
            "available": True,
            "speakers": speaker_tones,
            "sentence_details": sentence_details
        }
