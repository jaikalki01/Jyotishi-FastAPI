from enum import Enum

from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional, List, Union
from datetime import datetime, date


class UserBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    contactNo: Optional[str] = None
    countryCode: Optional[str] = None
    gender: Optional[str] = None
    role: str
    created_at: Optional[datetime] = None
    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserResponse(UserBase):
    id: str

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserPublicResponse(BaseModel):
    id: str
    name: str
    gender: Optional[str] = None
    role: str
    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
class CosmicServiceCreate(BaseModel):
    name: str
    price: float
    gst_percent: float = 18.0
    icon: Optional[str] = None

class CosmicServiceUpdate(BaseModel):
    name: Optional[str]
    price: Optional[float]
    gst_percent: Optional[float]
    icon: Optional[str]
    is_active: Optional[bool]


class CosmicServiceOut(BaseModel):
    id: int
    name: str
    price: float
    gst_percent: float
    final_price: float
    icon: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True   # ✅ Pydantic v2 # ✅ REQUIRED



class AppVersionUpdate(BaseModel):
    user_type: str   # NEW
    android_min_build: int
    ios_min_build: int
    force_update: bool
    update_message: str
    play_store_url: str
    app_store_url: str