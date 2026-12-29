from backend.services.sentiment_service import SentimentService

def test_sentence_details_reflect_actual_polarity():
    seg = [{"start": 0, "end": 20, "speaker": "Asha", "text": "I love this idea because it improves teamwork. It is great."},
           {"start": 20, "end": 40, "speaker": "Ben", "text": "This is a terrible plan and I hate the delays."}]
    out = SentimentService.analyze_turns(seg)
    if not out["available"]:
        import pytest; pytest.skip("vaderSentiment not installed")
    by = {d["sentence"]: d for d in out["sentence_details"]}
    pos = next(d for d in out["sentence_details"] if d["speaker"] == "Asha")
    neg = next(d for d in out["sentence_details"] if d["speaker"] == "Ben")
    assert pos["compound"] > 0.05 and pos["label"] == "Positive"
    assert neg["compound"] < -0.05 and neg["label"] == "Negative"
