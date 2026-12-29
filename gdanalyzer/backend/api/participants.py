"""Participants Management API Routes."""
from fastapi import APIRouter, Depends, HTTPException
from backend.database.models import ParticipantCreate, ParticipantUpdate
from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/participants", tags=["Participants"])

@router.get("")
def list_participants(user: dict = Depends(require_user)):
    participants = repository.list_participants(user["id"])
    return {"status": "success", "participants": participants, "count": len(participants)}

@router.post("")
def create_participant(req: ParticipantCreate, user: dict = Depends(require_user)):
    p = repository.create_participant(req.model_dump(), user["id"])
    return {"status": "success", "message": "Participant added successfully", "participant": p}

@router.get("/{participant_id}")
def get_participant(participant_id: int, user: dict = Depends(require_user)):
    p = repository.get_participant(participant_id, user["id"])
    if not p:
        raise HTTPException(status_code=404, detail="Participant not found.")
    return {"status": "success", "participant": p}

@router.put("/{participant_id}")
def update_participant(participant_id: int, req: ParticipantUpdate, user: dict = Depends(require_user)):
    p = repository.update_participant(participant_id, req.model_dump(exclude_unset=True), user["id"])
    if not p:
        raise HTTPException(status_code=404, detail="Participant not found.")
    return {"status": "success", "message": "Participant updated successfully", "participant": p}

@router.delete("/{participant_id}")
def delete_participant(participant_id: int, user: dict = Depends(require_user)):
    if not repository.delete_participant(participant_id, user["id"]):
        raise HTTPException(status_code=404, detail="Participant not found.")
    return {"status": "success", "message": "Participant deleted successfully"}
