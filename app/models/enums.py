import enum

class SessionType(str, enum.Enum):
    chat = "chat"
    audio_call = "audio_call"
    video_call = "video_call"


# class SessionStatus(str, enum.Enum):
#     pending = "pending"
#     accepted = "accepted"
#     declined = "declined"
#     active = "active"
#     ended = "ended"
#     cancelled = "cancelled"


class SessionStatus(enum.Enum):
    pending = "pending"
    accepted = "accepted"
    completed = "completed"  # <--- YOU MUST ADD THIS LINE
    rejected = "rejected"


class KYCStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    disapproved = "disapproved"


class WithdrawStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    success = "success"
    failed = "failed"
    rejected = "rejected"


class UserRole(str, enum.Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    OPS_ADMIN = "OPS_ADMIN"
    KYC_ADMIN = "KYC_ADMIN"