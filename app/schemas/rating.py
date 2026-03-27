# app/schemas/rating.py
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class CreateRating(BaseModel):
    user_id: str
    astrologer_id: str
    rating: int = Field(..., ge=1, le=10)   # ✅ FIXED (removed trailing comma)
    review: str | None = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class RatingResponse(BaseModel):
    id: int
    user_id: str
    astrologer_id: str
    rating: float
    review: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
class RatingUpdate(BaseModel):
    rating: Optional[float]
    review: Optional[str]
    reply: Optional[str]
    is_active: Optional[bool]
    is_deleted: Optional[bool]
    is_public: Optional[bool]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )

class RatingOut(BaseModel):
    id: int
    user_id: str
    astrologer_id: str
    rating: float
    review: Optional[str]
    reply: Optional[str]
    is_active: bool
    is_deleted: bool
    is_public: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )

