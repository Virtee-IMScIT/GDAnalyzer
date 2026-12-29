"""Discussion Content & Semantic Relevance Analysis Service."""
from typing import List, Dict, Any, Optional
import config
from modules import relevance, content_analysis, speaker_analysis

class ContentService:
    _embedder = None

    @classmethod
    def get_embedder(cls):
        """Loads SentenceTransformerEmbedder if sentence-transformers is installed,
        otherwise gracefully falls back to BagOfWordsEmbedder."""
        if cls._embedder is None:
            try:
                cls._embedder = relevance.SentenceTransformerEmbedder()
            except Exception:
                cls._embedder = relevance.BagOfWordsEmbedder()
        return cls._embedder

    @classmethod
    def analyze_content(cls, topic: str, segments: List[Dict[str, Any]], relevant_threshold: Optional[float] = None, borderline_threshold: Optional[float] = None) -> Dict[str, Any]:
        """Runs topic relevance, semantic embedding cosine similarity, vocabulary diversity (TTR),
        and turn-to-turn novelty."""
        embedder = cls.get_embedder()
        clean = speaker_analysis.clean_segments(segments)
        turns = speaker_analysis.merge_turns(clean)
        
        rel_thresh, bord_thresh = relevance.validate_thresholds(relevant_threshold, borderline_threshold)
        rows, vectors = relevance.analyze_relevance(topic, turns, embedder, rel_thresh, bord_thresh)
        repetitions = relevance.find_repetitions(rows, vectors)
        novelty_rows = content_analysis.novelty_rows(rows, vectors)

        speakers = sorted(list(set(t["speaker"] for t in turns if t["speaker"])))
        speaker_summaries = {}
        for spk in speakers:
            spk_turns = [t for t in turns if t["speaker"] == spk]
            combined_text = " ".join(t["text"] for t in spk_turns)
            speaker_summaries[spk] = {
                "vocabulary": content_analysis.vocabulary_stats(combined_text),
                "novelty": content_analysis.novelty_summary(novelty_rows, spk),
                "turn_count": len(spk_turns)
            }

        return {
            "topic": topic,
            "embedder": getattr(embedder, "name", type(embedder).__name__),
            "relevant_threshold": rel_thresh,
            "borderline_threshold": bord_thresh,
            "turns_analysis": rows,
            "repetitions": repetitions,
            "novelty_rows": novelty_rows,
            "speaker_summaries": speaker_summaries
        }
