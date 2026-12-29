import sqlite3
"""Authentication & User Profile API Routes."""
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from backend.database.models import (
    UserRegisterRequest, UserLoginRequest, ForgotPasswordRequest,
    ResetPasswordRequest, UserProfileUpdate
)
from backend.database import repository

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

def get_current_user(authorization: Optional[str] = Header(None)):
    """Return the authenticated user dict, or None when the token is missing/invalid."""
    if not authorization:
        return None
    user_id = repository.get_user_id_from_token(authorization)
    if not user_id:
        return None
    return repository.get_user_by_id(user_id)


def require_user(authorization: Optional[str] = Header(None)):
    """FastAPI dependency: rejects the request with 401 unless a valid token is supplied."""
    user = get_current_user(authorization)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

@router.post("/register")
def register(req: UserRegisterRequest):
    try:
        user = repository.create_user(
            name=req.name,
            email=req.email,
            password=req.password,
            organization=req.organization or "Institution"
        )
        token = repository.create_access_token(user["id"])
        return {
            "status": "success",
            "message": "User registered successfully",
            "access_token": token,
            "token_type": "bearer",
            "user": user
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Registration failed. Please try again.")

@router.post("/login")
def login(req: UserLoginRequest):
    user = repository.authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = repository.create_access_token(user["id"])
    return {
        "status": "success",
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest):
    import os
    code = repository.create_password_recovery(req.email)
    # No e-mail provider is wired in. Locally the code is returned so the flow is usable;
    # set GDA_EXPOSE_RECOVERY_CODE=false in any shared deployment.
    if os.getenv("GDA_EXPOSE_RECOVERY_CODE", "true").lower() in ("1", "true", "yes"):
        return {
            "status": "success",
            "message": f"Local mode: your recovery code is {code}.",
            "recovery_code": code,
        }
    return {
        "status": "success",
        "message": "If an account exists for that address, a recovery code has been issued.",
    }

@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest):
    ok = repository.verify_and_reset_password(req.email, req.recovery_code, req.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail="Invalid or expired recovery code.")
    return {
        "status": "success",
        "message": "Password reset successfully. You may now log in with your new password."
    }

@router.get("/me")
def get_profile(user: dict = Depends(require_user)):
    return {"status": "success", "user": user}

@router.put("/profile")
def update_profile(req: UserProfileUpdate, user: dict = Depends(require_user)):
    updates = req.model_dump(exclude_unset=True)
    updates.pop("new_password", None); updates.pop("current_password", None)   # use /auth/change-password
    try:
        updated = repository.update_user_profile(user["id"], updates)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="That email address is already in use.")
    return {"status": "success", "message": "Profile updated successfully", "user": updated}


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password")
def change_password(req: PasswordChange, user: dict = Depends(require_user)):
    try:
        repository.change_password(user["id"], req.current_password, req.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "success", "message": "Password changed successfully."}
