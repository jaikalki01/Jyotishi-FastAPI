from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class ReportRequest(BaseModel):
    astrologerId: str
    reason: Optional[str] = None


class BlockRequest(BaseModel):
    astrologerId: str


class ReportResponse(BaseModel):
    id: str
    customerId: str
    astrologerId: str
    reason: Optional[str]
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class BlockResponse(BaseModel):
    id: str
    customerId: str
    astrologerId: str
    isBlocked: bool
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
