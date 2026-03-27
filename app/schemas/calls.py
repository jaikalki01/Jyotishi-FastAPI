from typing import Optional
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from app.models.enums import SessionType, SessionStatus


class CreateSessionRequest(BaseModel):
    user_id: str
    astrologer_id: str
    session_type: SessionType


class SessionUser(BaseModel):
    id: str                       # string, not int
    name: Optional[str] = None
    contactNo: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class SessionRequestResponse(BaseModel):
    id: int
    room_id: Optional[str] = None
    user: Optional[SessionUser] = None
    session_type: SessionType
    status: SessionStatus
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )




class SessionTimerResponse(BaseModel):
    request_id: int
    status: str
    remaining_seconds: int
    is_expired: bool


class RequestTimeStateResponse(BaseModel):
    request_id: int
    status: str
    start_time: datetime      # When the user requested
    end_time: datetime        # When the request expires (Start + 10 mins)
    server_time: datetime     # Current time on server (for sync)


class UpdateSessionStatus(BaseModel):
    status: SessionStatus
