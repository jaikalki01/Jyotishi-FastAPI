# app/schemas/customerdetails.py


from pydantic import BaseModel, ConfigDict,EmailStr
from typing import Optional
from datetime import date, datetime


def to_camel(s: str) -> str:
    parts = s.split('_')
    return parts[0] + ''.join(p.title() for p in parts[1:])


class CustomerDetailBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        alias_generator=to_camel,
        validate_by_name=True
    )

    user_id: str
    email: Optional[str] = None
    name: Optional[str] = None
    contact_no: Optional[str] = None       # ← FIXED
    birth_date: Optional[date] = None
    birth_time: Optional[str] = None
    profile: Optional[str] = None
    profile_image: Optional[str] = None
    birth_place: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    location: Optional[str] = None
    pincode: Optional[int] = None
    gender: Optional[str] = None
    fcm_token: Optional[str] = None
    token: Optional[str] = None
    expiration_date: Optional[datetime] = None
    country_code: Optional[str] = None
    walletAmount: float | None = 0.0

class CustomerDetailCreate(CustomerDetailBase):
    pass


class CustomerDetailUpdate(CustomerDetailBase):
    pass


class CustomerDetailResponse(CustomerDetailBase):
    id: str
    is_online: Optional[bool] = None

    is_active: Optional[bool] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    profile_image_url: Optional[str] = None  # computed full URL for clients


class ApplyCouponRequest(BaseModel):
    user_id: str
    coupon_code: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class VerifyOtpRequest(BaseModel):
    contactNo: str
    countryCode: str
    otp: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str