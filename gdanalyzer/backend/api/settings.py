"""Application Settings API Routes."""
from fastapi import APIRouter, Depends, HTTPException
from backend.database.models import SettingsUpdate
from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("")
def get_settings(user: dict = Depends(require_user)):
    settings = repository.get_user_settings(user["id"])
    return {"status": "success", "settings": settings}

@router.put("")
def update_settings(req: SettingsUpdate, user: dict = Depends(require_user)):
    try:
        updated = repository.save_user_settings(user["id"], req.model_dump(exclude_unset=True))
        return {"status": "success", "message": "Settings updated successfully", "settings": updated}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
