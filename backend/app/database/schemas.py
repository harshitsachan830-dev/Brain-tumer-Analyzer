"""
Pydantic schemas for request validation and response serialization.
"""
from datetime import datetime
from typing import Optional, Dict, List
from pydantic import BaseModel, EmailStr


# ─── Auth Schemas ─────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ─── Scan Schemas ─────────────────────────────────────────────────────────────

class ScanResponse(BaseModel):
    id: int
    user_id: int
    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]
    original_image_path: str
    heatmap_image_path: Optional[str] = None
    report_path: Optional[str] = None
    patient_name: Optional[str] = None
    patient_age: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ScanListResponse(BaseModel):
    scans: List[ScanResponse]
    total: int
    page: int
    per_page: int


class PredictionResult(BaseModel):
    predicted_class: str
    display_name: str
    confidence: float
    probabilities: Dict[str, float]
    risk_level: str
    scan_id: int
    heatmap_url: str
    report_url: str


class DashboardStats(BaseModel):
    total_scans: int
    tumor_detected: int
    no_tumor: int
    class_breakdown: Dict[str, int]
    recent_scans: List[ScanResponse]
