from datetime import datetime
from typing import Optional, Literal

# app/schemas/auth.py
from pydantic import BaseModel, EmailStr

from app.models.enums import UserRole


class AdminLoginRequest(BaseModel):
    username: str   # accept email or contact (or "cc-contact" if you use that)
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class AgoraConfigBase(BaseModel):
    app_id: str
    app_certificate: Optional[str] = None
    app_name: Optional[str] = None
    environment: Optional[str] = "prod"
    status: Optional[bool] = True

class AgoraConfigCreate(AgoraConfigBase):
    pass

class AgoraConfigUpdate(BaseModel):
    app_certificate: Optional[str] = None
    app_name: Optional[str] = None
    environment: Optional[str] = None
    status: Optional[bool] = None

class AgoraConfigResponse(AgoraConfigBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AdminCreateRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    contactNo: str
    countryCode: str = "+91"
    role: UserRole
