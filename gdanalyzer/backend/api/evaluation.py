"""Evaluation & AI Modules API Router (Connecting all 8 AI Modules)."""
from fastapi import Depends, APIRouter, HTTPException, UploadFile, File, Form, Body
from typing import Optional, List, Dict, Any
from pathlib import Path
import config
from backend.services.transcription_service import TranscriptionService
from backend.services.speaker_service import SpeakerService
from backend.services.speech_quality_service import SpeechQualityService
from backend.services.content_service import ContentService
from backend.services.sentiment_service import SentimentService
from backend.services.visual_service import VisualService
from backend.services.scoring_service import ScoringService
from backend.database.models import EvaluationRunRequest
from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation AI Modules"])


def _apply_saved_defaults(req: EvaluationRunRequest, user_id: int) -> EvaluationRunRequest:
    """Fields the caller did not send fall back to the user's saved settings (never override explicit values)."""
    saved = repository.get_user_settings(user_id)
    given = req.model_fields_set
    if "slot_seconds" not in given and saved.get("default_slot_seconds"):
        req.slot_seconds = saved["default_slot_seconds"]
    if "expected_participants" not in given and saved.get("default_expected_participants"):
        req.expected_participants = req.expected_participants or saved["default_expected_participants"]
    if "relevant_threshold" not in given and saved.get("relevance_threshold") is not None:
        req.relevant_threshold = saved["relevance_threshold"]
    if "borderline_threshold" not in given and saved.get("borderline_threshold") is not None:
        req.borderline_threshold = saved["borderline_threshold"]
    w = saved.get("score_weights") or {}
    if "weights" not in given and any(v for v in w.values()):
        req.weights = w
    return req


@router.get("/session/{session_id}/transcript")
def get_session_transcript(session_id: int, user: dict = Depends(require_user)):
    """Segments (speaker, text, timing) of a stored evaluation, so analysis modules can re-run on real data."""
    sess = repository.get_session(session_id, user["id"])
    ev = repository.get_session_evaluation(session_id, user["id"]) if sess else None
    if not sess or not ev:
        raise HTTPException(status_code=404, detail="No stored evaluation found for this session.")
    turns = ev["results"].get("turns", [])
    segments = [{"start": t.get("start"), "end": t.get("end"), "speaker": t.get("speaker"), "text": t.get("text")} for t in turns]
    return {"status": "success", "session_id": session_id, "title": sess.get("title"), "topic": sess.get("topic"), "segments": segments}

@router.get("/sample-transcript")
def get_sample_transcript():
    """Returns the reference timestamped transcript for quick test runs and demo mode."""
    sample_file = Path(config.BASE_DIR) / "data" / "sample_transcript.txt"
    if sample_file.exists():
        text = sample_file.read_text(encoding="utf-8")
    else:
        text = (
            "[00:00] Asha: I think, um, AI will automate many repetitive jobs, but it will also create new roles that did not exist before.\n"
            "[00:14] Ben: My favourite sport is cricket, you know, and I watched a great match yesterday.\n"
            "[00:20] Chen: For example, factories already use robots, however people are still needed to design and maintain them.\n"
            "[00:35] Asha: Because technology changes quickly, workers should keep learning new skills, uh, especially digital skills.\n"
            "[00:48] Ben: I agree that learning new skills matters, especially digital skills for jobs of the future.\n"
            "[01:00] Chen: Governments could also fund retraining programmes so that displaced workers can move into new industries."
        )
    segments = TranscriptionService.parse_transcript_text(text)
    return {
        "status": "success",
        "topic": "Will AI replace human jobs?",
        "raw_text": text,
        "segments": segments
    }

# ----------------- Module 1: Speaker Identification & Time Tracking -----------------
@router.post("/speakers")
def evaluate_speakers(data: Dict[str, Any] = Body(...)):
    segments = data.get("segments", [])
    slot_seconds = data.get("slot_seconds", config.DEFAULT_SLOT_SECONDS)
    fixed_slots = data.get("fixed_slots", False)
    if not segments:
        raise HTTPException(status_code=400, detail="Segments list is required.")
    return {
        "status": "success",
        "module": "Speaker Identification & Time Tracking",
        "data": SpeakerService.process_speakers(segments, slot_seconds, fixed_slots)
    }

# ----------------- Module 2: Speech-to-Text -----------------
@router.post("/transcribe")
async def transcribe_media(
    file: Optional[UploadFile] = File(None),
    transcript_text: Optional[str] = Form(None),
    model_size: Optional[str] = Form("base")
):
    if transcript_text and transcript_text.strip():
        segments = TranscriptionService.parse_transcript_text(transcript_text)
        return {
            "status": "success",
            "method": "pasted_transcript",
            "segments": segments,
            "segment_count": len(segments),
            "note": "Parsed timestamped text transcript."
        }
    if not file:
        raise HTTPException(status_code=400, detail="Provide either an audio/video file or a pasted transcript.")
    
    contents = await file.read()
    try:
        res = TranscriptionService.transcribe(contents, file.filename, model_size)
        return res
    except Exception as e:
        # Graceful fallback explanation when heavy faster-whisper native library is loading
        raise HTTPException(status_code=400, detail=str(e))

# ----------------- Module 3: Speech Quality Analysis -----------------
@router.post("/speech-quality")
def evaluate_speech_quality(data: Dict[str, Any] = Body(...)):
    segments = data.get("segments", [])
    slot_seconds = data.get("slot_seconds", config.DEFAULT_SLOT_SECONDS)
    fixed_slots = data.get("fixed_slots", False)
    speaker = data.get("speaker")
    if not segments:
        raise HTTPException(status_code=400, detail="Segments list is required.")
    
    if speaker:
        return {
            "status": "success",
            "module": "Speech Quality Analysis",
            "speaker": speaker,
            "data": SpeechQualityService.analyze_speaker_speech(segments, speaker, slot_seconds, fixed_slots)
        }
    return {
        "status": "success",
        "module": "Speech Quality Analysis",
        "data": SpeechQualityService.analyze_all_speakers(segments, slot_seconds, fixed_slots)
    }

# ----------------- Module 4: Discussion Content Analysis -----------------
@router.post("/content")
def evaluate_content(data: Dict[str, Any] = Body(...)):
    topic = data.get("topic", "").strip()
    segments = data.get("segments", [])
    rel_thresh = data.get("relevant_threshold", config.RELEVANT_THRESHOLD)
    bord_thresh = data.get("borderline_threshold", config.BORDERLINE_THRESHOLD)
    if not topic:
        raise HTTPException(status_code=400, detail="Discussion topic is required.")
    if not segments:
        raise HTTPException(status_code=400, detail="Segments list is required.")
    
    res = ContentService.analyze_content(topic, segments, rel_thresh, bord_thresh)
    return {
        "status": "success",
        "module": "Discussion Content Analysis",
        "data": res
    }

# ----------------- Module 5: Sentiment Analysis -----------------
@router.post("/sentiment")
def evaluate_sentiment(data: Dict[str, Any] = Body(...)):
    segments = data.get("segments", [])
    if not segments:
        raise HTTPException(status_code=400, detail="Segments list is required.")
    res = SentimentService.analyze_turns(segments)
    return {
        "status": "success",
        "module": "Sentiment Analysis (VADER)",
        "data": res
    }

# ----------------- Module 6 & 7: Visual & Gesture Analysis -----------------
@router.get("/visual/status")
def get_visual_status():
    return VisualService.get_capabilities()

@router.post("/visual")
def evaluate_visual(data: Dict[str, Any] = Body(...)):
    return {
        "status": "success",
        "module": "Facial Expression & Gesture Detection",
        "capabilities": VisualService.get_capabilities()
    }

# ----------------- Module 8: Scoring & Report Generation -----------------
@router.post("/score")
def evaluate_scoring(req: EvaluationRunRequest, user: dict = Depends(require_user)):
    req = _apply_saved_defaults(req, user["id"])
    try:
        res = ScoringService.run_full_evaluation(
            topic=req.topic,
            segments=req.segments,
            slot_seconds=req.slot_seconds,
            fixed_slots=req.fixed_slots or False,
            expected_participants=req.expected_participants,
            relevant_threshold=req.relevant_threshold,
            borderline_threshold=req.borderline_threshold,
            weights=req.weights,
            visual_raw=req.visual_raw,
            visual_mode=req.visual_mode or "whole",
            visual_participant=req.visual_participant,
            is_demo=req.is_demo or False
        )
        return {
            "status": "success",
            "scores": res["scores"],
            "feedback": res["feedback"],
            "weights": res["meta"]["weights"]
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# ----------------- Full Pipeline Execution -----------------
@router.post("/run")
def run_complete_evaluation(req: EvaluationRunRequest, user: dict = Depends(require_user)):
    if req.session_id and not repository.get_session(req.session_id, user["id"]):
        raise HTTPException(status_code=404, detail="Session not found.")
    req = _apply_saved_defaults(req, user["id"])
    try:
        result = ScoringService.run_full_evaluation(
            topic=req.topic,
            segments=req.segments,
            slot_seconds=req.slot_seconds,
            fixed_slots=req.fixed_slots or False,
            expected_participants=req.expected_participants,
            relevant_threshold=req.relevant_threshold,
            borderline_threshold=req.borderline_threshold,
            weights=req.weights,
            visual_raw=req.visual_raw,
            visual_mode=req.visual_mode or "whole",
            visual_participant=req.visual_participant,
            is_demo=req.is_demo or False
        )
        
        session_id = req.session_id
        if not session_id:
            # Create session automatically if none was provided
            sess = repository.create_session({
                "title": f"GD on {req.topic[:40]}",
                "topic": req.topic,
                "status": "completed",
                "slot_seconds": req.slot_seconds or 120,
                "expected_participants": req.expected_participants or len(result["scores"])
            }, user_id=user["id"])
            session_id = sess["id"]

        eval_id = repository.save_evaluation_result(session_id, result)
        return {
            "status": "success",
            "session_id": session_id,
            "evaluation_id": eval_id,
            "result": repository._make_serializable(result)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis pipeline error: {str(e)}")
