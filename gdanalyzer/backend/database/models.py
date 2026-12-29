"""Pydantic schemas and models for GDAnalyzer."""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field

# ----------------- Auth Models -----------------
class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    organization: Optional[str] = "Corporate / Educational Institution"
    consent_accepted: bool = Field(True, description="Privacy & data consent flag")

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: Optional[bool] = False

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    recovery_code: str
    new_password: str = Field(..., min_length=6)

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    organization: Optional[str] = None
    avatar_url: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    avatar_url: Optional[str] = None
    organization: Optional[str] = None
    created_at: str

# ----------------- Participant Models -----------------
class ParticipantCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None
    student_id: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None

class ParticipantUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None
    student_id: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None

# ----------------- Session Models -----------------
class SessionCreate(BaseModel):
    title: str = Field(..., min_length=3)
    topic: str = Field(..., min_length=3)
    description: Optional[str] = None
    scheduled_time: Optional[str] = None
    duration_seconds: Optional[int] = 600
    slot_seconds: Optional[int] = 120 # 2-minute slot
    expected_participants: Optional[int] = 5
    participant_names: Optional[List[str]] = []
    relevance_threshold: Optional[float] = 0.45
    borderline_threshold: Optional[float] = 0.30
    raw_transcript: Optional[str] = None

class SessionUpdate(BaseModel):
    title: Optional[str] = None
    topic: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    scheduled_time: Optional[str] = None
    duration_seconds: Optional[int] = None
    slot_seconds: Optional[int] = None
    expected_participants: Optional[int] = None
    raw_transcript: Optional[str] = None
    clean_transcript: Optional[str] = None

# ----------------- Evaluation Models -----------------
class EvaluationRunRequest(BaseModel):
    session_id: Optional[int] = None
    topic: str
    segments: List[Dict[str, Any]]
    slot_seconds: Optional[int] = 120
    fixed_slots: Optional[bool] = False
    expected_participants: Optional[int] = None
    relevant_threshold: Optional[float] = 0.45
    borderline_threshold: Optional[float] = 0.30
    weights: Optional[Dict[str, float]] = None
    visual_raw: Optional[Dict[str, Any]] = None
    visual_mode: Optional[str] = "whole"
    visual_participant: Optional[str] = None
    is_demo: Optional[bool] = False
    save_to_history: Optional[bool] = True

# ----------------- Settings Models -----------------
class SettingsUpdate(BaseModel):
    default_slot_seconds: Optional[int] = None
    default_expected_participants: Optional[int] = None
    relevance_threshold: Optional[float] = None
    borderline_threshold: Optional[float] = None
    score_weights: Optional[Dict[str, float]] = None
    filler_context_mode: Optional[str] = None
    privacy_consent_required: Optional[bool] = None
    whisper_model_size: Optional[str] = None
    dark_mode: Optional[bool] = None
