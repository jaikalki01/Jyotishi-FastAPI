# top of app/models/models.py — keep these imports only once
from datetime import datetime
from uuid import uuid4
import uuid
import random
import string
import pytz

import uuid

from pydantic import ConfigDict, Field, BaseModel


def get_uuid():
    return str(uuid.uuid4())

from sqlalchemy import (
    Column, Integer, String,JSON, Float, ForeignKey, Boolean, DateTime, Text, Date, func, Index, Numeric, Enum
)
from sqlalchemy.orm import relationship, declarative_base, backref
from sqlalchemy import Enum as SAEnum
from sqlalchemy.sql.functions import current_user
from sqlalchemy.types import Enum as SQLEnum

from app.models.enums import WithdrawStatus
from app.schemas.calls import SessionStatus, SessionType

from sqlalchemy.dialects.mysql import CHAR

india_tz = pytz.timezone('Asia/Kolkata')

Base = declarative_base()
ROLE_PREFIX = {
    "customer": "customer",
    "astrologer": "astrologer",

    "SUPER_ADMIN": "SUPER_ADMIN",
    "KYC_ADMIN": "KYC_ADMIN",
    "OPS_ADMIN": "OPS_ADMIN"
}


def generate_prefixed_id(role: str) -> str:
    prefix = ROLE_PREFIX.get(role)

    if not prefix:
        raise ValueError("Invalid role")

    return f"{prefix}_{uuid.uuid4().hex}"

class User(Base):
    __tablename__ = "users"

    # FIXED: UUID primary key with default generator
    id = Column(String(50), primary_key=True, index=True,
                default=lambda: str(uuid.uuid4()), nullable=False)

    email = Column(String(100), unique=True, nullable=True)
    password = Column(String(255))
    contactNo = Column(String(50), nullable=True)
    countryCode = Column(String(10))
    name = Column(String(100))
    gender = Column(String(50))
    role = Column(String(50), nullable=False)
    lastSeen = Column(DateTime, default=lambda: datetime.now(india_tz))
    unread_count = Column(Integer, default=0)
    is_online = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, nullable=True, default=func.now(), server_default=func.now())

    session_requests = relationship("SessionRequest", back_populates="user", cascade="all, delete-orphan")
    fcm_token = Column(String(255), nullable=True)
    #reset_token = Column(String(100), nullable=True, index=True)
    #reset_token_expiry = Column(DateTime, nullable=True)
    astrologer_detail = relationship(
        "AstrologerDetail",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    customer_details = relationship(
        "CustomerDetail",
        back_populates="user",
        foreign_keys="CustomerDetail.user_id"
    )

    device_details = relationship(
        "UserDeviceDetail",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    wallets = relationship(
        "UserWallet",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    reviews = relationship("UserReview", back_populates="user")

class SignupOTP(Base):
    __tablename__ = "signup_otps"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    contact_no = Column(String(20), index=True)
    country_code = Column(String(10))
    email = Column(String(100))
    username = Column(String(100))

    otp = Column(String(6))
    is_verified = Column(Boolean, default=False)
    expires_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)


class AstrologerDetail(Base):
    __tablename__ = "astrologer_details"

    # Primary ID for this table
    astro_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    # Unique astrologer ID (internal identifier, NOT FK)

    # Foreign key linking to users table
    user_id = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Example astrologer-specific fields
    name = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, nullable=True)
    contactNo = Column(String(20), unique=True, nullable=False)
    countryCode = Column(String(10), nullable=True)
    isContactVerified = Column(Boolean, default=False)
    otpCode = Column(String(10), nullable=True)
    otpExpiry = Column(DateTime, nullable=True)
    birthDate = Column(DateTime, nullable=True)
    primarySkill = Column(String(255), nullable=True)
    astrologerCategoryId = Column(
        Integer,
        ForeignKey("astrologer_categories.id"),
        nullable=True
    )
    languageKnown = Column(String(255), nullable=True)
    profileImage = Column(String(255))
    chatCharge = Column(Integer, default=0)
    audioCallCharge = Column(Integer, default=0)
    videoCallCharge = Column(Integer, default=0)
    chatChargeUSD = Column(Float, default=0)
    audioCallChargeUSD = Column(Float, default=0)
    videoCallChargeUSD = Column(Float, default=0)
    experienceInYears = Column(Integer, nullable=True)
    currentCity = Column(String(255))
    highestQualification = Column(String(255), nullable=True)
    learnAstrology = Column(String(100))
    instaProfileLink = Column(String(255), nullable=True)
    facebookProfileLink = Column(String(255), nullable=True)
    linkedInProfileLink = Column(String(255), nullable=True)
    youtubeChannelLink = Column(String(255), nullable=True)
    websiteProfileLink = Column(String(255), nullable=True)
    minimumEarning = Column(Integer, nullable=True)
    maximumEarning = Column(Integer, nullable=True)
    monthlyEarning = Column(String(50), nullable=True)
    loginBio = Column(String(500), nullable=True)
    currentlyworkingfulltimejob = Column(String(255), nullable=True)
    goodQuality = Column(String(500), nullable=True)
    whatwillDo = Column(String(500), nullable=True)
    country = Column(String(100), nullable=True)
    createdBy = Column(String(50), nullable=True)
    modifiedBy = Column(String(50), nullable=True)
    nameofplateform = Column(String(255), nullable=True)
    referedPerson = Column(String(255), nullable=True)
    chatStatus = Column(String(50), nullable=True)
    chatWaitTime = Column(String(50), nullable=True)
    callStatus = Column(String(50), nullable=True)
    callWaitTime = Column(String(50), nullable=True)
    videoCallRate = Column(Integer, nullable=True)
    reportRate = Column(Integer, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    isVerified = Column(Boolean, default=False)
    totalOrder = Column(Integer, default=0)
    isActive = Column(Boolean, default=True)
    isDelete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz), onupdate=lambda: datetime.now(india_tz))
    isOnline = Column(Boolean, default=False)  # ✅ to show astrologer availability
    isBusy = Column(Boolean, default=False) # ✅ to prevent multiple parallel sessions
    isLive = Column(Boolean, default=False)  # ✅ Astrologer is currently live or not
    liveChannel = Column(String(100), nullable=True)  # ✅ Auto-generated Agora Channel Name
    liveStartedAt = Column(DateTime, nullable=True)
    sessionType = Column(String(20), nullable=True)  # ✅ "chat" / "audio" / "video"
    currentPrice = Column(Float, nullable=True)
    session_requests = relationship("SessionRequest", back_populates="astrologer", cascade="all, delete-orphan")
    fcm_token = Column(String(255), nullable=True)
    aadhaarNumber = Column(String(20), nullable=False)
    panNumber = Column(String(20), nullable=False)
    bankName = Column(String(100), nullable=False)
    accountNumber = Column(String(50), nullable=False)
    ifscCode = Column(String(20), nullable=False)
    upiId = Column(String(100), nullable=True)
    isApproved = Column(Boolean, default=False)
    # --- KYC Documents (Images) ---
    aadhaarFrontImage = Column(String(255), nullable=False)
    aadhaarBackImage = Column(String(255), nullable=False)
    panCardImage = Column(String(255), nullable=False)
    # ---------- Bank Documents (All Optional & Any One Required During Signup) ----------
    bankPassbookImage = Column(String(255), nullable=True)  # optional
    cancelledChequeImage = Column(String(255), nullable=True)  # optional
    bankStatementImage = Column(String(255), nullable=True)
    account_holder_name = Column(String(255), nullable=True)
    # <-- NEW COLUMN 🆕
    frozen_fields = Column(JSON, nullable=True)
    isFrozen = Column(Boolean, default=True)
    unlocked_fields = Column(JSON, nullable=True, default=[])  # stores list of fields that are unlocked

    # --- Verification Flags ---
    aadhaarVerified = Column(Boolean, default=False)
    panVerified = Column(Boolean, default=False)
    bankVerified = Column(Boolean, default=False)

    # --- Verification Timestamps ---
    aadhaarVerifiedAt = Column(DateTime, nullable=True)
    panVerifiedAt = Column(DateTime, nullable=True)
    bankVerifiedAt = Column(DateTime, nullable=True)


    liveExpiresAt = Column(DateTime, nullable=True)

    # --- relationships ---
    user = relationship("User", back_populates="astrologer_detail")

    availabilities = relationship(
        "AstrologerAvailability",
        back_populates="astrologer",
        foreign_keys="AstrologerAvailability.astrologerId"
    )

    reviews = relationship(
        "UserReview",
        back_populates="astrologer",
        cascade="all, delete-orphan"
    )

    followers = relationship(
        "AstrologerFollower",
        back_populates="astrologer",
        cascade="all, delete-orphan"
    )

    blocked_users = relationship("BlockedAstrologer", back_populates="astrologer")
    live_viewers = relationship("LiveViewer", back_populates="astrologer", cascade="all, delete-orphan")
    unlock_requests = relationship(
        "AstrologerUnlockRequest",
        back_populates="astrologer",
        cascade="all, delete-orphan"
    )
    ratings = relationship("Rating", back_populates="astrologer")
    wallet = relationship("AstrologerWallet", uselist=False, back_populates="astrologer")


class AstrologerUnlockRequest(Base):
    __tablename__ = "astrologer_unlock_requests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    astrologer_id = Column(String(36), ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"), nullable=False)
    requested_fields = Column(String(500))
    approved_fields = Column(String(500), nullable=True)
    status = Column(String(20), default="pending")  # pending / approved / rejected
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz), onupdate=lambda: datetime.now(india_tz))
    requested_by = Column(String(36), nullable=True)  # stores user_id of astrologer who requested
    new_values = Column(JSON)  # store the new values as JSON
    astrologer = relationship("AstrologerDetail", back_populates="unlock_requests")

class CustomerDetail(Base):
    __tablename__ = "customer_details"

    id = Column(String(100), primary_key=True, index=True)
    email = Column(String(100), unique=True, nullable=True)
    user_id = Column(String(100), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name = Column(String(255), nullable=False)

    contact_no = Column(String(50), nullable=True)
    birth_date = Column(Date, name="birth_date")
    birth_time = Column(String(50), name="birth_time")
    profile = Column(String(255))
    profile_image = Column(String(400), nullable=True)

    birth_place = Column(String(50), name="birth_place")
    address_line1 = Column(Text, name="address_line1")
    address_line2 = Column(Text, name="address_line2")
    location = Column(String(100))

    pincode = Column(Integer)
    gender = Column(String(30))

    is_active = Column(Boolean, default=False, name="is_active")
    is_online = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))

    fcm_token = Column(String(400))
    token = Column(Text)

    expiration_date = Column(DateTime, name="expiration_date")
    country_code = Column(String(45), name="country_code")

    deleted_at = Column(DateTime)
    coupon_used = Column(Boolean, default=False)
    coupon_code = Column(String(50), nullable=True)

    # Relationships
    user = relationship(
        "User",
        back_populates="customer_details",
        foreign_keys=[user_id]
    )
    following = relationship("AstrologerFollower", back_populates="user", cascade="all, delete-orphan")
    ratings = relationship("Rating", back_populates="customer")


class ChatRoom(Base):
    __tablename__ = "chat_rooms"

    id = Column(
        String(80),
        primary_key=True,
        default=lambda: f"room_{uuid.uuid4().hex}"  # ✅ AUTO ID
    )

    customer_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    astrologer_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    # OPTIONAL (recommended to keep)
    astrologer_id = Column(
        String(36),
        ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"),
        nullable=True
    )
    current_session_type = Column(
        Enum(SessionType),
        nullable=True  # ✅ allow NULL
    )

    current_session_status = Column(
        Enum(SessionStatus),
        nullable=False,
        default=SessionStatus.pending  # ✅ default pending
    )
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))

    customer = relationship("User", foreign_keys=[customer_user_id])
    astrologer_user = relationship("User", foreign_keys=[astrologer_user_id])

    messages = relationship("ChatMessage", back_populates="room")



class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)

    room_id = Column(
        String(80),
        ForeignKey("chat_rooms.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    sender_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    receiver_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    sender_name = Column(String(100), nullable=True)
    receiver_name = Column(String(100), nullable=True)
    content = Column(Text, nullable=False)
    meta_data = Column(JSON, nullable=True)

    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))

    # Relationships
    room = relationship("ChatRoom", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_user_id])
    receiver = relationship("User", foreign_keys=[receiver_user_id])

    __table_args__ = (
        Index("ix_chat_room_created", "room_id", "created_at"),
    )



class LiveChatMessage(Base):
    __tablename__ = "live_chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)

    live_channel = Column(String(120), index=True, nullable=False)

    sender_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    sender_name = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    sender = relationship("User")


class LiveViewer(Base):
    __tablename__ = "live_viewers"

    id = Column(Integer, primary_key=True, autoincrement=True)

    live_channel = Column(String(120), index=True, nullable=False)

    astrologer_astro_id = Column(
        String(36),
        ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"),
        nullable=False
    )

    viewer_user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    joined_at = Column(DateTime, default=datetime.utcnow)
    left_at = Column(DateTime, nullable=True)

    astrologer = relationship("AstrologerDetail", back_populates="live_viewers")
    viewer = relationship("User")


class SessionRequest(Base):
    __tablename__ = "session_requests"

    id = Column(Integer, primary_key=True, index=True)

    room_id = Column(
        String(80),
        ForeignKey("chat_rooms.id", ondelete="SET NULL"),
        nullable=True
    )

    user_id = Column(
        String(50),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    astrologer_id = Column(
        String(36),
        ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"),
        nullable=False
    )

    session_type = Column(Enum(SessionType), nullable=False)
    status = Column(Enum(SessionStatus), default=SessionStatus.pending)

    # 🔥 NEW FIELDS
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)

    duration = Column(Integer, default=0)   # in minutes
    amount = Column(Float, default=0.0)

    user_name = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="session_requests")
    astrologer = relationship("AstrologerDetail", back_populates="session_requests")




class WalletTransaction(Base):
    __tablename__ = "wallettransaction"

    id = Column(Integer, primary_key=True, autoincrement=True)

    amount = Column(Float, nullable=False)
    # ✅ NEW COLUMN
    astrologer_amount = Column(Float, nullable=True, default=0)

    transaction_type = Column(String(45), nullable=False)
    is_credit = Column(Boolean, nullable=False)
    status = Column(String(45), default="success")
    reason = Column(String(255), nullable=True)  # ✅ ADD THIS


    from_user_id = Column(String(50), ForeignKey("users.id"))
    to_user_id = Column(String(50), ForeignKey("users.id"))

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    from_user = relationship(
        "User",
        foreign_keys=[from_user_id],
        backref="sent_transactions"
    )

    to_user = relationship(
        "User",
        foreign_keys=[to_user_id],
        backref="received_transactions"
    )

    to_astrologer = relationship(
        "AstrologerDetail",
        primaryjoin="foreign(WalletTransaction.to_user_id)==AstrologerDetail.user_id",
        viewonly=True
    )

    @property
    def to_user_name(self):
        if self.to_user:
            return self.to_user.name
        if self.to_astrologer:
            return self.to_astrologer.name
        return None

class WithdrawalRequest(Base):
    __tablename__ = "withdrawal_requests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    astrologer_id = Column(
        String(36),
        ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"),
        nullable=False
    )

    amount = Column(Float, nullable=False)  # Requested amount

    # 🔹 Platform details
    platform_percent = Column(Float, default=30)
    platform_amount = Column(Float, default=0)

    # 🔹 TDS details
    tds_percent = Column(Float, default=0)
    tds_amount = Column(Float, default=0)

    # 🔹 Final payable
    payable_amount = Column(Float, default=0)

    status = Column(String(20), default="pending")
    payout_method = Column(String(10))

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())

    astrologer = relationship("AstrologerDetail")

class AstrologerAvailability(Base):
    __tablename__ = "astrologer_availabilities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    astrologerId = Column(String(36), ForeignKey("astrologer_details.astro_id"), nullable=False)

    fromTime = Column(String(255))
    toTime = Column(String(255))
    day = Column(String(255), nullable=False)
    isActive = Column(Boolean, default=True, nullable=False)
    isDelete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    createdBy = Column(Integer, nullable=False)
    modifiedBy = Column(Integer, nullable=False)

    astrologer = relationship(
        "AstrologerDetail",
        back_populates="availabilities",
        foreign_keys=[astrologerId]
    )

# models.py — quick revert to legacy shape

# >>> in app/models/models.py (ensure this exact block exists)

# ... other imports ...

class UserWallet(Base):
    __tablename__ = "user_wallets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    wallet_id = Column(String(36), nullable=True)
    amount = Column(Float, default=0)

    is_active = Column(Boolean, default=True, name="is_active")
    is_delete = Column(Boolean, default=False, name="is_delete")

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="wallets")







class AstrologerCategory(Base):
    __tablename__ = "astrologer_categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    isActive = Column(Boolean, default=True, nullable=False)
    isDelete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))





class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    displayOrder = Column(Integer)
    isActive = Column(Boolean, default=True, nullable=False)
    isDelete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))


class Language(Base):
    __tablename__ = "languages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    languageName = Column(String(255), nullable=False)
    languageCode = Column(String(45))
    language_sign = Column(String(45))
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))

class UserDeviceDetail(Base):
    __tablename__ = "user_device_details"

    id = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"),primary_key=True, nullable=False)
    appId = Column(String(20), nullable=False)
    deviceId = Column(String(255))
    fcmToken = Column(String(255))
    deviceLocation = Column(String(255))
    deviceManufacturer = Column(String(255))
    deviceModel = Column(String(255))
    appVersion = Column(String(255))
    isActive = Column(Boolean, default=True)
    isDelete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    user = relationship("User", back_populates="device_details", passive_deletes=True)


class AstrologerWallet(Base):
    __tablename__ = "astrologer_wallets"

    wallet_id = Column(String(50), primary_key=True, default=lambda: str(uuid4()))
    astrologer_id = Column(String(36), ForeignKey("astrologer_details.astro_id"), unique=True, nullable=False)

    pan_number = Column(String(20), nullable=True)
    pan_verified = Column(Boolean, default=False)
    amount = Column(Float, default=0.00, nullable=False)
    blocked_amount = Column(Float, default=0.00, nullable=False)
    isActive = Column(Boolean, default=True, nullable=False)
    isDelete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz), onupdate=lambda: datetime.now(india_tz))

    astrologer = relationship("AstrologerDetail", back_populates="wallet")

class AstrologerFollower(Base):
    __tablename__ = "astrologer_followers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    astrologerId = Column(String(50), ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"), nullable=False)
    userId = Column(String(50), ForeignKey("customer_details.id", ondelete="CASCADE"), nullable=False)

    isActive = Column(Boolean, default=True)
    isDelete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(india_tz))
    updated_at = Column(DateTime, default=lambda: datetime.now(india_tz))


    astrologer = relationship("AstrologerDetail", back_populates="followers")
    user = relationship("CustomerDetail", back_populates="following")




class UserReview(Base):
    __tablename__ = "user_reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    userId = Column(String(50), ForeignKey("users.id"), nullable=False)
    rating = Column(Float(precision=2), nullable=False)
    review = Column(String(255), nullable=False)
    astrologerId = Column(String(36), ForeignKey("astrologer_details.astro_id"), nullable=True)  # ✅ fix here
    reply = Column(String(100), nullable=True)
    isActive = Column(Boolean, default=True)
    isDelete = Column(Boolean, default=False)
    isPublic = Column(Boolean, nullable=True)
    created_at = Column(DateTime, nullable=True, default=func.now())
    updated_at = Column(DateTime, nullable=True, default=func.now(), onupdate=func.now())
    createdBy = Column(Integer, nullable=False)
    modifiedBy = Column(Integer, nullable=False)

    # Relationships
    user = relationship("User", back_populates="reviews")
    astrologer = relationship("AstrologerDetail", back_populates="reviews")




class AstrologerReport(Base):
    __tablename__ = "astrologer_reports"

    id = Column(String(50), primary_key=True, default=lambda: f"report_{uuid.uuid4().hex}")
    customerId = Column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    astrologerId = Column(String(36), ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"), nullable=False)  # ✅ fix FK
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("User", foreign_keys=[customerId])
    astrologer = relationship("AstrologerDetail", foreign_keys=[astrologerId])  # ✅ fix relationship



class BlockedAstrologer(Base):
    __tablename__ = "blocked_astrologers"

    id = Column(String(100), primary_key=True, default=lambda: f"block_{uuid.uuid4().hex}")
    customerId = Column(String(100), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    astrologerId = Column(String(100), ForeignKey("astrologer_details.astro_id", ondelete="CASCADE"), nullable=False)
    isBlocked = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
 # ✅ fixed class name


    customer = relationship("User", foreign_keys=[customerId])
    astrologer = relationship("AstrologerDetail", back_populates="blocked_users")

    # app/models/astrologer_request.py (or inside your models file)

    # --- Astrologer request enums & model (module-level) ---

    # --- Astrologer request enums & model (module-level) ---
    from enum import Enum as PyEnum  # keep one import at top of file

# --- Astrologer request enums & model (module-level) ---

class Rating(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(String(100), ForeignKey("customer_details.id"), nullable=False)
    astrologer_id = Column(String(100), ForeignKey("astrologer_details.astro_id"), nullable=False)

    rating = Column(Float, nullable=False)
    review = Column(String(500), nullable=True)
    reply = Column(String(300), nullable=True)

    is_active = Column(Boolean, default=True)
    is_deleted = Column(Boolean, default=False)
    is_public = Column(Boolean, default=True)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # ⭐ FIX: MUST BE INSIDE CLASS
    customer = relationship("CustomerDetail", back_populates="ratings")
    astrologer = relationship("AstrologerDetail", back_populates="ratings")



class AgoraConfig(Base):
    __tablename__ = "agora_configs"

    id = Column(Integer, primary_key=True, index=True)
    app_id = Column(String(255), nullable=False, unique=True)
    app_certificate = Column(String(255), nullable=True)
    app_name = Column(String(100), nullable=True)
    environment = Column(String(50), default="prod")  # dev/staging/prod
    status = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())



class AstrologerForgotPassword(Base):
    __tablename__ = "astrologer_forgot_password"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    astrologer_id = Column(String(36), nullable=False)
    otp_code = Column(String(6), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    verified = Column(Boolean, default=False)
    reset_token = Column(String(255), nullable=True, index=True)
    reset_expires_at = Column(DateTime, nullable=True)


class AstrologerPendingChanges(Base):
    __tablename__ = "astrologer_pending_changes"

    id = Column(Integer, primary_key=True, index=True)
    astrologer_id = Column(String(36), ForeignKey("astrologer_details.astro_id"), nullable=False)
    # TEXT FIELDS
    name = Column(String(100),nullable=True)
    email = Column(String(100), nullable=True)
    contactNo = Column(String(100), nullable=True)
    countryCode = Column(String(100), nullable=True)
    primarySkill = Column(String(100), nullable=True)
    astrologerCategoryId = Column(String(100), nullable=True)
    languageKnown = Column(String(100), nullable=True)
    experienceInYears = Column(Integer, nullable=True)
    currentCity = Column(String(100), nullable=True)
    highestQualification = Column(String(100), nullable=True)
    learnAstrology = Column(String(100), nullable=True)
    instaProfileLink = Column(String(100), nullable=True)
    facebookProfileLink = Column(String(100), nullable=True)
    linkedInProfileLink = Column(String(100), nullable=True)
    youtubeChannelLink = Column(String(100), nullable=True)
    websiteProfileLink = Column(String(100), nullable=True)
    loginBio = Column(String(100), nullable=True)
    aadhaarNumber = Column(String(100), nullable=True)
    panNumber = Column(String(100), nullable=True)
    bankName = Column(String(100), nullable=True)
    accountNumber = Column(String(100), nullable=True)
    ifscCode = Column(String(100), nullable=True)
    upiId = Column(String(100), nullable=True)

    # IMAGE FIELDS
    aadhaarFront = Column(String(100), nullable=True)
    aadhaarBack = Column(String(100), nullable=True)
    panCardImage = Column(String(100), nullable=True)
    bankPassbookImage = Column(String(100), nullable=True)
    cancelledChequeImage = Column(String(100), nullable=True)
    bankStatementImage = Column(String(100), nullable=True)
    profileImage = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

class Banner1(Base):
    __tablename__ = "banner1"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    image_url = Column(String(1024), nullable=False)
    status = Column(Boolean, default=True)   # active/inactive
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now(), server_default=func.now())




class AdminDeviceToken(Base):
    __tablename__ = "admin_device_tokens"

    id = Column(String(36), primary_key=True, default=get_uuid)  # length added for UUID
    astrologer_id = Column(String(36), ForeignKey("astrologer_details.astro_id"), index=True, nullable=False)
    device_token = Column(String(255), nullable=False)
    device_type = Column(String(50), nullable=True)

class Coupon(Base):
    __tablename__ = "coupons"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    max_usage = Column(Integer, default=500)
    used_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())

class CouponUsage(Base):
    __tablename__ = "coupon_usage"

    id = Column(String(50), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("customer_details.id"), nullable=False)
    coupon_id = Column(Integer, ForeignKey("coupons.id"), nullable=False)  # <- fix table name
    applied_at = Column(DateTime, default=datetime.utcnow)


# app/models/cosmic_service.py
from sqlalchemy import Column, Integer, String, Boolean, Float
from app.utils.database import Base

class CosmicService(Base):
    __tablename__ = "cosmic_services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    price = Column(Float, nullable=False)
    gst_percent = Column(Float, default=18.0)
    final_price = Column(Float, nullable=False)
    icon = Column(String(50), nullable=True)

    is_active = Column(Boolean, default=True)
    is_deleted = Column(Boolean, default=False)

class AdminCredential(Base):
    __tablename__ = "admin_credentials"

    id = Column(
        String(50),
        primary_key=True,
        index=True,
        default=lambda: str(uuid.uuid4())
    )

    client_id = Column(String(100), unique=True, nullable=False)
    client_secret = Column(String(255), nullable=False)

    salt_key_1 = Column(String(255), nullable=False)
    salt_key_2 = Column(String(255), nullable=False)
    salt_key_3 = Column(String(255), nullable=False)

    aadhaar_number = Column(String(20), nullable=True)
    pan_number = Column(String(20), nullable=True)

    bank_account_number = Column(String(50), nullable=True)
    bank_ifsc = Column(String(20), nullable=True)
    bank_name = Column(String(100), nullable=True)

    upi_id = Column(String(100), nullable=True)
    payout_api = Column(String(255), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), index=True)

    # ✅ OTP
    token = Column(String(10), nullable=True, index=True)
    expires_at = Column(DateTime, nullable=True)

    # ✅ RESET TOKEN
    reset_token = Column(String(255), nullable=True, index=True)
    reset_expires_at = Column(DateTime, nullable=True)

    is_used = Column(Boolean, default=False)


class LoginOTP(Base):
    __tablename__ = "login_otp"

    id = Column(Integer, primary_key=True, index=True)

    # 📱 Mobile number (primary identifier)
    mobile = Column(String(255))

    # 🔐 OTP
    otp = Column(String(10), nullable=False)

    # ⏰ Expiry
    expires_at = Column(DateTime, nullable=False)

    # ✅ One-time use flag
    is_verified = Column(Boolean, default=False)


class AppVersion(Base):
    __tablename__ = "app_versions"

    id = Column(Integer, primary_key=True, index=True)
    user_type = Column(String, index=True)  # NEW (customer / astrologer)

    android_min_build = Column(Integer, nullable=False)
    ios_min_build = Column(Integer, nullable=False)

    force_update = Column(Boolean, default=False)

    update_message = Column(String(255))

    play_store_url = Column(String(255))
    app_store_url = Column(String(255))