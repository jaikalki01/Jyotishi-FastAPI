# app/schemas/astrologer.py
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class AstrologerDetailResponse(BaseModel):
    astro_id: Optional[str] = None
    email: str | None = None
    name: Optional[str] = None
    contactNo: Optional[str] = None
    isContactVerified: Optional[bool] = None
    birthDate: Optional[datetime] = None
    primarySkill: Optional[str] = None
    languageKnown: Optional[str] = None
    profileImage: Optional[str] = None  # URL/path
    chatCharge: Optional[int] = 0
    audioCallCharge: Optional[int] = 0
    videoCallCharge: Optional[int] = 0
    chatChargeUSD: Optional[float]
    audioCallChargeUSD: Optional[float]
    videoCallChargeUSD: Optional[float]

    experienceInYears: Optional[int] = None
    currentCity: Optional[str] = None
    highestQualification: Optional[str] = None
    learnAstrology: Optional[str] = None
    astrologerCategoryId: Optional[str] = None

    # social links
    instaProfileLink: Optional[str] = None
    facebookProfileLink: Optional[str] = None
    linkedInProfileLink: Optional[str] = None
    youtubeChannelLink: Optional[str] = None
    websiteProfileLink: Optional[str] = None

    # earnings / meta
    minimumEarning: Optional[int] = None
    maximumEarning: Optional[int] = None
    monthlyEarning: Optional[str] = None
    loginBio: Optional[str] = None
    currentlyworkingfulltimejob: Optional[str] = None
    goodQuality: Optional[str] = None
    whatwillDo: Optional[str] = None

    # verification & counts
    isVerified: Optional[bool] = None
    totalOrder: Optional[int] = None

    # location / status
    country: Optional[str] = None
    isActive: Optional[bool] = None
    isDelete: Optional[bool] = None
    isOnline : Optional[bool] = None # ✅ to show astrologer availability
    isBusy : Optional[bool] = None  # ✅ to prevent multiple parallel sessions
    isLive : Optional[bool] = None

    # KYC fields
    aadhaarNumber: Optional[str] = None
    panNumber: Optional[str] = None
    bankName: Optional[str] = None
    accountNumber: Optional[str] = None
    ifscCode: Optional[str] = None
    upiId: Optional[str] = None
    account_holder_name: Optional[str] = None
    # KYC file URLs
    aadhaarFrontImage: Optional[str] = None
    aadhaarBackImage: Optional[str] = None
    panCardImage: Optional[str] = None
    bankPassbookImage: Optional[str] = None

    # timestamps / audit
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    createdBy: Optional[str] = None
    modifiedBy: Optional[str] = None

    # other
    nameofplateform: Optional[str] = None
    referedPerson: Optional[str] = None
    chatStatus: Optional[str] = None
    chatWaitTime: Optional[str] = None
    callStatus: Optional[str] = None
    callWaitTime: Optional[str] = None
    videoCallRate: Optional[int] = None
    reportRate: Optional[int] = None
    availabilitiesId: Optional[int] = None
    walletBalance: float | None = 0.0
    model_config = ConfigDict(from_attributes=True, validate_by_name=True)


class AstrologerDetailUpdate(BaseModel):
    # fields allowed for partial update
    availabilitiesId: Optional[int] = None
    birthDate: Optional[datetime] = None
    primarySkill: Optional[str] = None
    languageKnown: Optional[str] = None
    profileImage: Optional[str] = None
    charge: Optional[int] = None
    experienceInYears: Optional[int] = None
    currentCity: Optional[str] = None
    highestQualification: Optional[str] = None
    learnAstrology: Optional[str] = None
    astrologerCategoryId: Optional[str] = None
    instaProfileLink: Optional[str] = None
    facebookProfileLink: Optional[str] = None
    linkedInProfileLink: Optional[str] = None
    youtubeChannelLink: Optional[str] = None
    websiteProfileLink: Optional[str] = None
    minimumEarning: Optional[int] = None
    maximumEarning: Optional[int] = None
    loginBio: Optional[str] = None
    currentlyworkingfulltimejob: Optional[str] = None
    goodQuality: Optional[str] = None
    whatwillDo: Optional[str] = None
    isVerified: Optional[bool] = None
    totalOrder: Optional[int] = None
    country: Optional[str] = None
    isActive: Optional[bool] = None
    isDelete: Optional[bool] = None
    monthlyEarning: Optional[str] = None
    referedPerson: Optional[str] = None
    chatStatus: Optional[str] = None
    chatWaitTime: Optional[str] = None
    callStatus: Optional[str] = None
    callWaitTime: Optional[str] = None
    videoCallRate: Optional[int] = None
    reportRate: Optional[int] = None
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, validate_by_name=True)


class AstrologerSignupRequest(BaseModel):
    # Note: actual signup route receives form + files (multipart),
    # this schema is useful for docs / tests if you also accept JSON.
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    contactNo: str
    countryCode: str
    name: str
    gender: Optional[str] = None
    isContactVerified: Optional[bool] = False
    otpCode: Optional[str] = None
    otpExpiry: Optional[datetime] = None
    birthDate: Optional[datetime] = None
    primarySkill: Optional[str] = None
    languageKnown: Optional[str] = None
    profileImage: Optional[str] = None
    charge: Optional[int] = 0
    experienceInYears: Optional[int] = 0
    currentCity: Optional[str] = None
    highestQualification: Optional[str] = None
    learnAstrology: Optional[str] = None
    astrologerCategoryId: Optional[str] = None
    instaProfileLink: Optional[str] = None
    facebookProfileLink: Optional[str] = None
    linkedInProfileLink: Optional[str] = None
    youtubeChannelLink: Optional[str] = None
    websiteProfileLink: Optional[str] = None
    minimumEarning: Optional[int] = 0
    maximumEarning: Optional[int] = 0
    monthlyEarning: Optional[str] = None
    totalOrder: Optional[int] = 0
    currentlyworkingfulltimejob: Optional[str] = None
    nameofplateform: Optional[str] = None
    referedPerson: Optional[str] = None
    loginBio: Optional[str] = None
    goodQuality: Optional[str] = None
    whatwillDo: Optional[str] = None
    isVerified: Optional[bool] = False
    isActive: Optional[bool] = True
    isDelete: Optional[bool] = False
    chatStatus: Optional[str] = None
    chatWaitTime: Optional[str] = None
    callStatus: Optional[str] = None
    callWaitTime: Optional[str] = None
    videoCallRate: Optional[int] = 0
    reportRate: Optional[int] = 0
    createdBy: Optional[str] = None
    modifiedBy: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, validate_by_name=True)


class AstrologerWalletCreate(BaseModel):
    amount: Decimal = Decimal(0)
    isActive: bool = True
    isDelete: bool = False

    model_config = ConfigDict(from_attributes=True, validate_by_name=True)


class AstrologerWalletResponse(BaseModel):
    id: str
    amount: Decimal
    isActive: bool
    isDelete: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, validate_by_name=True)

class WithdrawRequest(BaseModel):
    amount: float

class WithdrawSchema(BaseModel):
    amount: float = Field(..., gt=0, description="Amount to withdraw")
    payout_method: Optional[str] = Field(None, description="bank / upi")

    class Config:
        from_attributes = True

class WithdrawResponse(BaseModel):
    id: str
    amount: float
    platform_percent: float
    platform_amount: float
    tds_percent: float
    tds_amount: float
    payable_amount: float
    status: str
    payout_method: Optional[str]

    model_config = ConfigDict(from_attributes=True)
# ----------------
class BannerBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[bool] = True

class BannerCreate(BannerBase):
    # image sent as UploadFile in multipart/form-data
    pass

class BannerUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[bool] = None
    # image handled separately as UploadFile
    class Config:
        from_attributes = True

class Banner1Out(BannerBase):
    id: str
    image_url: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class OnlineStatusUpdate(BaseModel):
    astro_id: str
    isOnline: bool

class AdminSendNotification(BaseModel):
    astrologer_id: Optional[str] = None     # If None -> send to all astrologers
    title: str
    body: str
    type: Optional[str] = "GENERAL"
    data: Optional[dict] = None