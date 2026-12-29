"""Session history API – built from the authenticated user's own sessions and stored reports."""
from fastapi import APIRouter, HTTPException, Depends
from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/history", tags=["Session History"])


@router.get("")
def list_history(user: dict = Depends(require_user)):
    sessions = repository.list_sessions(user_id=user["id"])
    reports = repository.list_all_reports(user["id"])
    names = sorted({r["speaker_label"] for r in reports if r.get("speaker_label")})
    return {"status": "success", "sessions": sessions, "participants": names, "count": len(sessions)}


@router.get("/participant/{name}")
def participant_history(name: str, user: dict = Depends(require_user)):
    hist = [
        {k: r.get(k) for k in ("session_id", "session_title", "session_topic", "speaker_label", "overall_score",
                               "relevance_score", "participation_score", "structure_score", "initiative_score",
                               "speech_quality_score", "created_at")}
        for r in repository.list_all_reports(user["id"]) if r.get("speaker_label") == name
    ]
    return {"status": "success", "speaker": name, "history": hist}


@router.get("/{session_id}")
def get_session_history_records(session_id: int, user: dict = Depends(require_user)):
    if not repository.get_session(session_id, user["id"]):
        raise HTTPException(status_code=404, detail="Session not found.")
    records = [r for r in repository.list_all_reports(user["id"]) if r["session_id"] == session_id]
    return {"status": "success", "session_id": session_id, "records": records}


@router.delete("/clear")
def clear_history(user: dict = Depends(require_user)):
    """Deletes only the caller's own sessions (and, via cascade, their evaluations and reports)."""
    removed = 0
    for s in repository.list_sessions(user_id=user["id"]):
        if repository.delete_session(s["id"], user["id"]):
            removed += 1
    return {"status": "success", "message": f"Removed {removed} session(s).", "removed": removed}
