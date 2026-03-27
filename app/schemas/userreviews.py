from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class UserReviewBase(BaseModel):
    rating: float = Field(..., ge=1, le=5)
    review: Optional[str] = None
    astrologerId: str
    reply: Optional[str] = None
    isActive: Optional[bool] = True
    isDelete: Optional[bool] = False
    isPublic: Optional[bool] = True

    model_config = ConfigDict(from_attributes=True)

class UserReviewCreate(UserReviewBase):
    pass

class UserReviewUpdate(BaseModel):
    rating: Optional[float] = Field(None, ge=1, le=5)
    review: Optional[str]
    reply: Optional[str]
    isActive: Optional[bool]
    isDelete: Optional[bool]
    isPublic: Optional[bool]

    model_config = ConfigDict(from_attributes=True)




class UserReviewResponse(BaseModel):
    id: int
    userId: str
    astrologerId: str
    rating: float
    review: Optional[str]
    reply: Optional[str]

    isActive: bool
    isDelete: bool
    isPublic: Optional[bool]

    createdBy: str          # ✅ FIXED
    modifiedBy: str         # ✅ FIXED

    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)

class AdminReviewUpdate(BaseModel):
    rating: Optional[float] = Field(None, ge=0, le=5)
    review: Optional[str]
    reply: Optional[str]
    is_active: Optional[bool]
    is_deleted: Optional[bool]
    is_public: Optional[bool]
    modified_by: Optional[int]

    model_config = ConfigDict(from_attributes=True, validate_by_name=True)

class AdminReviewResponse(BaseModel):
    id: int
    user_id: str
    user_name: Optional[str]
    astrologer_id: Optional[str]
    astrologer_name: Optional[str]
    rating: float
    review: Optional[str]
    reply: Optional[str]
    is_active: Optional[bool]
    is_deleted: Optional[bool]
    is_public: Optional[bool]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]