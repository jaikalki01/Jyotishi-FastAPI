from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal
from datetime import datetime


class UserWalletCreate(BaseModel):
    user_id: str
    amount: Optional[float] = 0.0
    isActive: Optional[bool] = True
    isDelete: Optional[bool] = False

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserWalletResponse(BaseModel):
    id: str
    user_id: str
    amount: float
    isActive: bool
    isDelete: bool
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class TopUpRequest(BaseModel):
    amount: float

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class SendMoneyRequest(BaseModel):
    user_id: str
    astrologer_id: str
    amount: float
    type: Optional[str] = "send_money"  # can be chat/audio_call/video_call/send_money

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UpdateWalletRequest(BaseModel):
    amount: float
    transaction_type: str = Field(..., alias="transactionType")  # frontend sends "transactionType"

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class WalletDetailResponse(BaseModel):
    id: str
    user_id: str
    amount: float
    isActive: bool
    isDelete: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
