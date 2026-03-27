from datetime import datetime
from decimal import Decimal
from typing import Optional, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class UpdateWalletRequest(BaseModel):
    amount: float

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class WalletTransactionResponse(BaseModel):
    id: int
    amount: float
    # ✅ NEW FIELD
    astrologerAmount: float | None = Field(0, alias="astrologer_amount")

    transactionType: str = Field(..., alias="transaction_type")
    isCredit: bool = Field(..., alias="is_credit")
    status: str

    fromUserId: str | None = Field(None, alias="from_user_id")
    fromUserName: str | None = None

    toUserId: str | None = Field(None, alias="to_user_id")
    toUserName: str | None = None

    duration: str | None = None

    createdAt: datetime = Field(..., alias="created_at")
    updatedAt: datetime = Field(..., alias="updated_at")

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True,
        populate_by_name=True
    )



class WalletSendRequest(BaseModel):
    sender_id: str
    receiver_id: str
    amount: float

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class WalletSendResponse(BaseModel):
    message: str
    sender_wallet: dict[str, Any]
    receiver_wallet: dict[str, Any]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UpdateWalletResponse(BaseModel):
    user_id: UUID
    balance: float   # frontend expects balance, backend stores in `amount`
    currency: str = "INR"

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )



# CLIENT ID

class AdminCredentialBase(BaseModel):
    client_id: str
    client_secret: str

    salt_key_1: str
    salt_key_2: str
    salt_key_3: str

    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None

    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_name: Optional[str] = None

    upi_id: Optional[str] = None
    payout_api: Optional[str] = None

    is_active: bool = True


class AdminCredentialCreate(AdminCredentialBase):
    pass


class AdminCredentialUpdate(BaseModel):
    client_secret: Optional[str] = None

    salt_key_1: Optional[str] = None
    salt_key_2: Optional[str] = None
    salt_key_3: Optional[str] = None

    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None

    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_name: Optional[str] = None

    upi_id: Optional[str] = None
    payout_api: Optional[str] = None

    is_active: Optional[bool] = None


class AdminCredentialResponse(AdminCredentialBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True