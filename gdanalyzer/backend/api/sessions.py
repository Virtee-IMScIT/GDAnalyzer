"""GD Sessions Management API Routes."""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from backend.database.models import SessionCreate, SessionUpdate
from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/sessions", tags=["GD Sessions"])

@router.get("")
def list_sessions(status: Optional[str] = Query(None), user: dict = Depends(require_user)):
    sessions = repository.list_sessions(user_id=user["id"], status=status)
    return {"status": "success", "sessions": sessions, "count": len(sessions)}

@router.post("")
def create_session(req: SessionCreate, user: dict = Depends(require_user)):
    try:
        session = repository.create_session(req.model_dump(), user_id=user["id"])
        return {"status": "success", "message": "GD Session created successfully", "session": session}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{session_id}")
def get_session_detail(session_id: int, user: dict = Depends(require_user)):
    session = repository.get_session(session_id, user["id"])
    if not session:
        raise HTTPException(status_code=404, detail="GD Session not found.")
    return {"status": "success", "session": session}

@router.put("/{session_id}")
def update_session(session_id: int, req: SessionUpdate, user: dict = Depends(require_user)):
    session = repository.update_session(session_id, req.model_dump(exclude_unset=True), user["id"])
    if not session:
        raise HTTPException(status_code=404, detail="GD Session not found.")
    return {"status": "success", "message": "GD Session updated", "session": session}

@router.delete("/{session_id}")
def delete_session(session_id: int, user: dict = Depends(require_user)):
    if not repository.delete_session(session_id, user["id"]):
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"status": "success", "message": "GD Session deleted successfully"}
