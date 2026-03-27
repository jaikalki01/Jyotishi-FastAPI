import json
import os
import shutil
import uuid
from math import ceil
from operator import and_

from sqlalchemy import or_, func, String

from pathlib import Path
from app.crud.admin_astrologer import soft_delete_astrologer, restore_astrologer

from fastapi import APIRouter, Depends, HTTPException, Query, Form, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List, Literal, cast
from datetime import datetime, date
import math
from app.crud.admin_customer import restore_customer
from app.models.enums import WithdrawStatus, SessionStatus, SessionType
from app.schemas.category import CategoryResponse, CategoryUpdate
from app.schemas.refund import RefundRequest
from app.schemas.userreviews import AdminReviewResponse, UserReviewUpdate
from app.schemas.wallettransaction import WalletTransactionResponse, AdminCredentialCreate, AdminCredentialResponse, \
    AdminCredentialUpdate
from app.utils.database import get_db
from app.utils.authenticate import (
    get_current_user,
    require_permissions,
    hash_password,
    verify_password,
    create_access_token,
)

from app.models.models import (
    User,
    AstrologerDetail,
    CustomerDetail,
    WithdrawalRequest,
    Coupon,
    CosmicService, ChatMessage, AstrologerUnlockRequest, WalletTransaction, AstrologerWallet, AstrologerCategory,
    UserWallet, Banner1, ChatRoom, SessionRequest, UserReview, Rating, AstrologerPendingChanges, AdminCredential,
    AgoraConfig, india_tz, AppVersion,
)

from app.schemas.authentication import AdminCreateRequest, AgoraConfigCreate, AgoraConfigResponse, AgoraConfigUpdate
from app.schemas.astrologer import AstrologerDetailResponse, Banner1Out
from app.schemas.customerdetails import CustomerDetailResponse, ChangePasswordRequest
from app.schemas.user_schemas import CosmicServiceCreate, CosmicServiceUpdate, CosmicServiceOut, AppVersionUpdate

from app.constants.roles import UserRole
from app.constants.permissions import (
    ADMIN_CREATE,
    KYC_APPROVE,
    KYC_STATUS_VIEW,
    CUSTOMER_VIEW,
    ASTROLOGER_VIEW,
    WITHDRAWAL_MANAGE,
    COUPON_MANAGE,
    COSMIC_MANAGE, SESSION_VIEW, ADMIN_ALL, REVENUE_VIEW, WALLET_VIEW, COSMIC_MANAGE, BANNER_VIEW, AGORA_CONFIG_VIEW,
    AGORA_CONFIG_UPDATE, AGORA_CONFIG_DELETE, AGORA_CONFIG_CREATE
)
from app.utils.hashing import pwd_cxt

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


# ========================= Utility ============================= #

UPLOAD_DIR = "static/uploads"
def save_file(file: UploadFile, folder="profile"):
    if file is None:
        return None

    os.makedirs(f"{UPLOAD_DIR}/{folder}", exist_ok=True)

    file_ext = file.filename.split(".")[-1]
    unique_name = f"{datetime.now().timestamp()}.{file_ext}"
    file_path = f"{UPLOAD_DIR}/{folder}/{unique_name}"

    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())

    return file_path

# ========================= Router ============================= #

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


class Hash:
    @staticmethod
    def bcrypt(password: str) -> str:
        return pwd_cxt.hash(password)

    @staticmethod
    def verify(hashed_password: str, plain_password: str) -> bool:
        return pwd_cxt.verify(plain_password, hashed_password)


@router.post("/login")
def admin_login(email: str, password: str, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == email, User.is_deleted == False).first()
    if not user or not verify_password(password, user.password):
        raise HTTPException(400, "Invalid credentials")

    if user.role not in {
        UserRole.SUPER_ADMIN.value,
        UserRole.OPS_ADMIN.value,
        UserRole.KYC_ADMIN.value,
    }:
        raise HTTPException(403, "Not an admin")

    token = create_access_token({"sub": str(user.id)})

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "admin_id": user.id,
        "name": user.name,
    }


@router.put("/change-password")
def change_admin_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),   # 👈 logged-in admin
):
    # ✅ Ensure user is admin
    if user.role not in {"SUPER_ADMIN", "OPS_ADMIN", "KYC_ADMIN"}:
        raise HTTPException(403, "Admin access required")

    # ✅ Verify old password
    if not verify_password(payload.old_password, user.password):
        raise HTTPException(400, "Old password is incorrect")

    # ✅ Hash & update new password
    user.password = hash_password(payload.new_password)
    user.updated_at = datetime.utcnow()

    db.commit()

    return {"success": True, "message": "Password changed successfully"}

# ============================================================= #
#                    CREATE ADMIN API ADDED HERE                #
# ============================================================= #

# @router.post("/create-admin")
# def create_admin(db: Session = Depends(get_db)):
#     # Check if admin already exists
#     admin = db.query(User).filter(User.role == "admin").first()
#     if admin:
#         return {"message": "Admin already created"}
#
#     new_admin = User(
#         id="Admin@123",
#         email="admin@jyotishi.com",
#         password=hash_password("Admin@123"),
#         role="admin",
#         name="Super Admin",
#         contactNo="0000000000",
#         countryCode="+91",
#         gender="other"
#     )
#
#     db.add(new_admin)
#     db.commit()
#     db.refresh(new_admin)
#
#     return {"message": "Admin created successfully", "admin_id": new_admin.id}
#

# @router.post("/create-admin")
# def create_admin(
#     payload: AdminCreateRequest,
#     db: Session = Depends(get_db),
#     user=Depends(require_permissions(ADMIN_CREATE)),
# ):
#     try:
#         role = UserRole(payload.role)
#     except ValueError:
#         raise HTTPException(400, "Invalid admin role")
#
#     if db.query(User).filter(User.email == payload.email).first():
#         raise HTTPException(400, "Email already exists")
#
#     admin = User(
#         name=payload.name,
#         email=payload.email,
#         password=hash_password(payload.password),
#         contactNo=payload.contactNo,
#         countryCode=payload.countryCode,
#         role=role.value,
#         is_active=True,
#         is_deleted=False,
#     )
#
#     db.add(admin)
#     db.commit()
#     db.refresh(admin)
#
#     return {
#         "success": True,
#         "admin_id": admin.id,
#         "role": admin.role,
#     }




# ------------ KYC Verification (Form-data only) ---------------- #


class KYCApproveRequest(BaseModel):
    aadhaarVerified: Optional[bool] = None  # ✅ None = don't change
    panVerified: Optional[bool] = None
    bankVerified: Optional[bool] = None


@router.put("/kyc/approve/{astro_id}")
def approve_kyc(
    astro_id: str,
    payload: KYCApproveRequest,
    user=Depends(require_permissions(KYC_APPROVE)),
    db: Session = Depends(get_db),
):
    astro = db.query(AstrologerDetail).filter_by(astro_id=astro_id).first()
    if not astro:
        raise HTTPException(404, "Astrologer not found")

    # ✅ Check if at least one field is provided
    if (
        payload.aadhaarVerified is None
        and payload.panVerified is None
        and payload.bankVerified is None
    ):
        raise HTTPException(
            400,
            "At least one field required: aadhaarVerified, panVerified, or bankVerified"
        )

    now = datetime.utcnow()

    # -------------------------
    # ✅ UPDATE ONLY PROVIDED FIELDS
    # -------------------------

    # Aadhaar
    if payload.aadhaarVerified is not None:
        astro.aadhaarVerified = payload.aadhaarVerified

        if payload.aadhaarVerified:
            astro.aadhaarVerifiedAt = astro.aadhaarVerifiedAt or now
        else:
            astro.aadhaarVerifiedAt = None

    # PAN
    if payload.panVerified is not None:
        astro.panVerified = payload.panVerified

        if payload.panVerified:
            astro.panVerifiedAt = astro.panVerifiedAt or now
        else:
            astro.panVerifiedAt = None

    # Bank
    if payload.bankVerified is not None:
        astro.bankVerified = payload.bankVerified

        if payload.bankVerified:
            astro.bankVerifiedAt = astro.bankVerifiedAt or now
        else:
            astro.bankVerifiedAt = None

    # -------------------------
    # ✅ AUTO-APPROVE IF ALL VERIFIED
    # -------------------------
    all_verified = (
        astro.aadhaarVerified
        and astro.panVerified
        and astro.bankVerified
    )

    astro.isApproved = all_verified
    astro.isVerified = all_verified

    astro.updated_at = now

    db.commit()
    db.refresh(astro)

    return {
        "message": "KYC updated successfully",
        "astro_id": astro.astro_id,
        "name": astro.name,

        # Current Status
        "aadhaarVerified": astro.aadhaarVerified,
        "panVerified": astro.panVerified,
        "bankVerified": astro.bankVerified,
        "isApproved": astro.isApproved,
        "isVerified": astro.isVerified,

        # Timestamps
        "aadhaarVerifiedAt": astro.aadhaarVerifiedAt,
        "panVerifiedAt": astro.panVerifiedAt,
        "bankVerifiedAt": astro.bankVerifiedAt,

        # What was changed
        "fields_updated": {
            "aadhaarVerified": payload.aadhaarVerified is not None,
            "panVerified": payload.panVerified is not None,
            "bankVerified": payload.bankVerified is not None,
        },
    }



@router.get("/kyc/pending")
def get_pending_kyc(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    astro_id: str | None = Query(None),
    search: str | None = Query(None, description="Search by name, email, contact"),
    status: str | None = Query(None, description="aadhaar, pan, bank, profile, all"),
    from_date: str | None = Query(None),
    to_date: str | None = Query(None),
    db: Session = Depends(get_db),
    user=Depends(require_permissions(KYC_APPROVE)),
):
    # -------------------------
    # BASE QUERY: Pending KYC
    # -------------------------
    query = db.query(AstrologerDetail).filter(
        or_(
            AstrologerDetail.aadhaarVerified == False,
            AstrologerDetail.panVerified == False,
            AstrologerDetail.bankVerified == False,
            AstrologerDetail.isVerified == False,
        )
    )

    # -------------------------
    # FILTERS
    # -------------------------

    # Astro ID filter
    if astro_id:
        query = query.filter(AstrologerDetail.astro_id == astro_id)

    # ✅ Search filter
    if search:
        search_term = search.strip()
        query = query.filter(
            or_(
                AstrologerDetail.name.ilike(f"%{search_term}%"),
                AstrologerDetail.email.ilike(f"%{search_term}%"),
                AstrologerDetail.contactNo.ilike(f"%{search_term}%"),
                AstrologerDetail.astro_id.ilike(f"%{search_term}%"),
            )
        )

    # ✅ Status filter (filter by specific pending type)
    if status:
        status = status.lower().strip()
        if status == "aadhaar":
            query = query.filter(AstrologerDetail.aadhaarVerified == False)
        elif status == "pan":
            query = query.filter(AstrologerDetail.panVerified == False)
        elif status == "bank":
            query = query.filter(AstrologerDetail.bankVerified == False)
        elif status == "profile":
            query = query.filter(AstrologerDetail.isVerified == False)

    # Date filters
    if from_date:
        try:
            start = datetime.strptime(from_date, "%Y-%m-%d")
            query = query.filter(AstrologerDetail.created_at >= start)
        except ValueError:
            raise HTTPException(400, "Invalid from_date format. Use YYYY-MM-DD")

    if to_date:
        try:
            end = datetime.strptime(to_date, "%Y-%m-%d")
            query = query.filter(
                AstrologerDetail.created_at <= end + timedelta(days=1)
            )
        except ValueError:
            raise HTTPException(400, "Invalid to_date format. Use YYYY-MM-DD")

    # -------------------------
    # COUNT & PAGINATION
    # -------------------------
    total = query.count()
    offset = (page - 1) * limit

    astrologers = (
        query.order_by(AstrologerDetail.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    # -------------------------
    # BUILD RESPONSE
    # -------------------------
    result = []
    for a in astrologers:
        pending_items = []

        if not a.aadhaarVerified:
            pending_items.append("Aadhaar Verification Pending")

        if not a.panVerified:
            pending_items.append("PAN Verification Pending")

        if not a.bankVerified:
            pending_items.append("Bank Verification Pending")

        if not a.isVerified:
            pending_items.append("Profile Review Pending")

        result.append({
            "astro_id": a.astro_id,
            "name": a.name,
            "email": a.email,
            "contactNo": a.contactNo,
            "created_at": a.created_at,

            # Images
            "aadhaarFrontImage": a.aadhaarFrontImage,
            "aadhaarBackImage": a.aadhaarBackImage,
            "panCardImage": a.panCardImage,
            "bankProofImage": a.bankPassbookImage or a.cancelledChequeImage or a.bankStatementImage,

            # Status
            "aadhaarVerified": a.aadhaarVerified,
            "panVerified": a.panVerified,
            "bankVerified": a.bankVerified,
            "profileVerified": a.isVerified,
            "isApproved": a.isApproved,

            # Timestamps
            "aadhaarVerifiedAt": a.aadhaarVerifiedAt,
            "panVerifiedAt": a.panVerifiedAt,
            "bankVerifiedAt": a.bankVerifiedAt,

            # Pending
            "pending": pending_items,
            "pending_count": len(pending_items),
        })

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "data": result,
    }





# ============= Today's Revenue ================================ #

class TodayRevenueResponse(BaseModel):
    date: str
    total_credit: float
    total_debit: float
    total_revenue: float
    total_transactions: int

@router.get("/revenue/today", response_model=TodayRevenueResponse)
def get_todays_revenue(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(REVENUE_VIEW)),
):
    today_start = datetime.now().replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    tx = db.query(WalletTransaction).filter(
        WalletTransaction.created_at >= today_start
    ).all()

    total_credit = sum(t.amount for t in tx if t.is_credit)
    total_debit = sum(t.amount for t in tx if not t.is_credit)

    return TodayRevenueResponse(
        date=today_start.strftime("%Y-%m-%d"),
        total_credit=round(total_credit, 2),
        total_debit=round(total_debit, 2),
        total_revenue=round(total_credit - total_debit, 2),
        total_transactions=len(tx),
    )
# ========= Helper for Pagination ============================== #

def make_meta(total: int, page: int, size: int):
    pages = ceil(total / size) if size else 1
    return {"total": total, "page": page, "size": size, "pages": pages}

# ================= Astrologers ================================ #

@router.get(
    "/astrologers_all_list/list",
    response_model=dict
)
def list_astrologers(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),

    # ✅ SIMPLE FILTERS
    is_deleted: Optional[bool] = Query(
        None,
        description="true = deleted, false = not deleted"
    ),

    is_active: Optional[bool] = Query(
        None,
        description="true = active, false = inactive"
    ),

    # ✅ SEARCH FILTERS
    name: Optional[str] = Query(None),
    email: Optional[str] = Query(None),
    contactNo: Optional[int] = Query(None),
    astro_id: Optional[str] = Query(None),

    # ✅ ONLINE FILTER
    is_online: Optional[bool] = Query(None),

    # ✅ DATE FILTERS
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),

    user=Depends(require_permissions(ASTROLOGER_VIEW)),
    db: Session = Depends(get_db)
):
    offset = (page - 1) * size
    filters = []

    # ✅ APPLY ONLY IF PROVIDED
    if is_deleted is not None:
        filters.append(AstrologerDetail.isDelete == is_deleted)

    if is_active is not None:
        filters.append(AstrologerDetail.isActive == is_active)

    # ---------------- SEARCH FILTERS ----------------
    if name:
        filters.append(AstrologerDetail.name.ilike(f"%{name}%"))

    if email:
        filters.append(AstrologerDetail.email.ilike(f"%{email}%"))

    if contactNo:
        filters.append(AstrologerDetail.contactNo == contactNo)

    if astro_id:
        filters.append(AstrologerDetail.astro_id == astro_id)

    if is_online is not None:
        filters.append(AstrologerDetail.isOnline == is_online)

    # ---------------- DATE FILTER ----------------
    if from_date and to_date:
        filters.append(
            AstrologerDetail.created_at.between(
                datetime.combine(from_date, datetime.min.time()),
                datetime.combine(to_date, datetime.max.time())
            )
        )
    elif from_date:
        filters.append(
            AstrologerDetail.created_at >= datetime.combine(
                from_date, datetime.min.time()
            )
        )
    elif to_date:
        filters.append(
            AstrologerDetail.created_at <= datetime.combine(
                to_date, datetime.max.time()
            )
        )

    # ---------------- QUERY ----------------
    query = (
        db.query(
            AstrologerDetail,
            func.coalesce(AstrologerWallet.amount, 0).label("wallet_balance")
        )
        .outerjoin(
            AstrologerWallet,
            (AstrologerWallet.astrologer_id == AstrologerDetail.astro_id)
            & (AstrologerWallet.isActive == True)
            & (AstrologerWallet.isDelete == False)
        )
        .filter(*filters)
    )

    total_records = query.count()

    records = (
        query
        .order_by(AstrologerDetail.created_at.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    result = []

    for astro, wallet_balance in records:
        response = AstrologerDetailResponse.from_orm(astro)
        response.contactNo = str(astro.contactNo) if astro.contactNo else None
        response.walletBalance = float(wallet_balance or 0.0)
        result.append(response)

    return {
        "total": total_records,
        "page": page,
        "size": size,
        "data": result
    }



@router.put("/astro_reactivate/{astro_id}")
def reactivate_astrologer(
    astro_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),
):
    if not restore_astrologer(db, astro_id):
        raise HTTPException(404, "Astrologer not found or not deleted")

    return {"message": "Astrologer reactivated successfully"}


@router.get("/astrologers_details/{astrologer_id}", response_model=AstrologerDetailResponse)
def astrologer_detail(
    astrologer_id: str,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    astrologer = (
        db.query(AstrologerDetail)
        .filter(
            AstrologerDetail.astro_id == astrologer_id,
            AstrologerDetail.isDelete == False
        )
        .first()
    )
    if not astrologer:
        raise HTTPException(status_code=404, detail="Astrologer not found")

    # 💰 Wallet (only for allowed roles)
    wallet = db.query(AstrologerWallet).filter(
        AstrologerWallet.astrologer_id == astrologer_id,
        AstrologerWallet.isDelete == False,
        AstrologerWallet.isActive == True
    ).first()

    wallet_balance = wallet.amount if wallet else 0.0

    response = AstrologerDetailResponse.from_orm(astrologer)
    response.walletBalance = wallet_balance

    return response
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/jpg"]


@router.patch("/astrologers_patch/{astrologer_id}")
def admin_update_astrologer(
    astrologer_id: str,
    current_user = Depends(require_permissions(ASTROLOGER_VIEW)),

    name: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    contactNo: Optional[int] = Form(None),
    countryCode: Optional[int] = Form(None),
    primarySkill: Optional[str] = Form(None),
    astrologerCategoryId: Optional[int] = Form(None),
    languageKnown: Optional[str] = Form(None),

    chatCharge: Optional[float] = Form(None),
    audioCallCharge: Optional[float] = Form(None),
    videoCallCharge: Optional[float] = Form(None),

    chatChargeUSD: Optional[float] = Form(None),
    audioCallChargeUSD: Optional[float] = Form(None),
    videoCallChargeUSD: Optional[float] = Form(None),

    experienceInYears: Optional[int] = Form(None),
    currentCity: Optional[str] = Form(None),
    highestQualification: Optional[str] = Form(None),
    learnAstrology: Optional[str] = Form(None),

    instaProfileLink: Optional[str] = Form(None),
    facebookProfileLink: Optional[str] = Form(None),
    linkedInProfileLink: Optional[str] = Form(None),
    youtubeChannelLink: Optional[str] = Form(None),
    websiteProfileLink: Optional[str] = Form(None),

    minimumEarning: Optional[int] = Form(None),
    maximumEarning: Optional[int] = Form(None),
    monthlyEarning: Optional[str] = Form(None),
    loginBio: Optional[str] = Form(None),

    currentlyworkingfulltimejob: Optional[str] = Form(None),
    goodQuality: Optional[str] = Form(None),
    whatwillDo: Optional[str] = Form(None),
    country: Optional[str] = Form(None),

    modifiedBy: Optional[str] = Form(None),
    nameofplateform: Optional[str] = Form(None),
    referedPerson: Optional[str] = Form(None),

    chatStatus: Optional[str] = Form(None),
    chatWaitTime: Optional[int] = Form(None),
    callStatus: Optional[str] = Form(None),
    callWaitTime: Optional[str] = Form(None),

    videoCallRate: Optional[int] = Form(None),
    reportRate: Optional[int] = Form(None),

    aadhaarNumber: Optional[int] = Form(None),
    panNumber: Optional[str] = Form(None),
    bankName: Optional[str] = Form(None),
    accountNumber: Optional[int] = Form(None),
    ifscCode: Optional[str] = Form(None),
    upiId: Optional[str] = Form(None),

    isApproved: Optional[bool] = Form(None),

    profileImage: Optional[UploadFile] = File(None),
    aadhaarFrontImage: Optional[UploadFile] = File(None),
    aadhaarBackImage: Optional[UploadFile] = File(None),
    panCardImage: Optional[UploadFile] = File(None),
    bankPassbookImage: Optional[UploadFile] = File(None),
    cancelledChequeImage: Optional[UploadFile] = File(None),
    bankStatementImage: Optional[UploadFile] = File(None),

    db: Session = Depends(get_db),
):
    # ---------- FETCH ASTRO ----------
    astro = db.query(AstrologerDetail).filter(
        AstrologerDetail.astro_id == astrologer_id,
        AstrologerDetail.isDelete == False
    ).first()

    if not astro:
        raise HTTPException(404, "Astrologer not found")

    # ---------- BASIC VALIDATIONS ----------
    if contactNo is not None and (contactNo <= 0 or len(str(contactNo)) < 8):
        raise HTTPException(400, "Invalid contact number")

    if countryCode is not None and countryCode <= 0:
        raise HTTPException(400, "Invalid country code")

    if experienceInYears is not None and experienceInYears < 0:
        raise HTTPException(400, "Experience cannot be negative")

    if chatWaitTime is not None and chatWaitTime < 0:
        raise HTTPException(400, "Chat wait time cannot be negative")

    # ---------- CHARGE VALIDATION ----------
    for value, name_ in [
        (chatCharge, "Chat charge"),
        (audioCallCharge, "Audio call charge"),
        (videoCallCharge, "Video call charge"),
        (videoCallRate, "Video call rate"),
        (reportRate, "Report rate"),
    ]:
        if value is not None and value < 0:
            raise HTTPException(400, f"{name_} cannot be negative")

    if chatChargeUSD is not None and chatCharge is None:
        raise HTTPException(400, "chatChargeUSD requires chatCharge")

    if audioCallChargeUSD is not None and audioCallCharge is None:
        raise HTTPException(400, "audioCallChargeUSD requires audioCallCharge")

    if videoCallChargeUSD is not None and videoCallCharge is None:
        raise HTTPException(400, "videoCallChargeUSD requires videoCallCharge")

    # ---------- FK VALIDATION ----------
    if astrologerCategoryId in (0, "0"):
        astrologerCategoryId = None

    if astrologerCategoryId is not None:
        category = db.query(AstrologerCategory).filter(
            AstrologerCategory.id == astrologerCategoryId,
            AstrologerCategory.isDelete == False
        ).first()

        if not category:
            raise HTTPException(400, "Invalid astrologer category")

    # ---------- FILE VALIDATION ----------
    file_map = {
        "profileImage": profileImage,
        "aadhaarFrontImage": aadhaarFrontImage,
        "aadhaarBackImage": aadhaarBackImage,
        "panCardImage": panCardImage,
        "bankPassbookImage": bankPassbookImage,
        "cancelledChequeImage": cancelledChequeImage,
        "bankStatementImage": bankStatementImage,
    }

    prefix_map = {
        "profileImage": "profile",
        "aadhaarFrontImage": "aadhaar/front",
        "aadhaarBackImage": "aadhaar/back",
        "panCardImage": "pan",
        "bankPassbookImage": "bank/passbook",
        "cancelledChequeImage": "bank/cheque",
        "bankStatementImage": "bank/statement",
    }

    for key, file in file_map.items():
        if file:
            if file.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(400, "Only JPG and PNG images allowed")
            setattr(astro, key, save_file(file, prefix_map[key]))

    # ---------- UPDATE FIELDS ----------
    update_data = {
        "name": name,
        "email": email,
        "contactNo": contactNo,
        "countryCode": countryCode,
        "primarySkill": primarySkill,
        "astrologerCategoryId": astrologerCategoryId,
        "languageKnown": languageKnown,
        "chatCharge": chatCharge,
        "audioCallCharge": audioCallCharge,
        "videoCallCharge": videoCallCharge,
        "chatChargeUSD": chatChargeUSD,
        "audioCallChargeUSD": audioCallChargeUSD,
        "videoCallChargeUSD": videoCallChargeUSD,
        "experienceInYears": experienceInYears,
        "currentCity": currentCity,
        "highestQualification": highestQualification,
        "learnAstrology": learnAstrology,
        "instaProfileLink": instaProfileLink,
        "facebookProfileLink": facebookProfileLink,
        "linkedInProfileLink": linkedInProfileLink,
        "youtubeChannelLink": youtubeChannelLink,
        "websiteProfileLink": websiteProfileLink,
        "minimumEarning": minimumEarning,
        "maximumEarning": maximumEarning,
        "monthlyEarning": monthlyEarning,
        "loginBio": loginBio,
        "currentlyworkingfulltimejob": currentlyworkingfulltimejob,
        "goodQuality": goodQuality,
        "whatwillDo": whatwillDo,
        "country": country,
        "modifiedBy": modifiedBy,
        "nameofplateform": nameofplateform,
        "referedPerson": referedPerson,
        "chatStatus": chatStatus,
        "chatWaitTime": chatWaitTime,
        "callStatus": callStatus,
        "callWaitTime": callWaitTime,
        "videoCallRate": videoCallRate,
        "reportRate": reportRate,
        "aadhaarNumber": aadhaarNumber,
        "panNumber": panNumber,
        "bankName": bankName,
        "accountNumber": accountNumber,
        "ifscCode": ifscCode,
        "upiId": upiId,
        "isApproved": isApproved,
    }

    for key, value in update_data.items():
        if value is not None and hasattr(astro, key):
            setattr(astro, key, value)

    db.commit()
    db.refresh(astro)

    return {
        "message": "Astrologer updated successfully",
        "data": {c: getattr(astro, c) for c in astro.__table__.columns.keys()}
    }




TEXT_FIELDS = [
    "name","email","contactNo","countryCode","primarySkill","astrologerCategoryId",
    "languageKnown","experienceInYears","currentCity","highestQualification",
    "learnAstrology","instaProfileLink","facebookProfileLink","linkedInProfileLink",
    "youtubeChannelLink","websiteProfileLink","loginBio","aadhaarNumber","panNumber",
    "bankName","accountNumber","ifscCode","upiId"
]

IMAGE_FIELDS = [
    "aadhaarFrontImage","aadhaarBackImage","panCardImage","bankPassbookImage",
    "cancelledChequeImage","bankStatementImage","profileImage"
]

ALL_UNLOCK_FIELDS = TEXT_FIELDS + IMAGE_FIELDS


# Keep these lists in a single place (shared with other modules)
def normalize_fields(raw):
    if not raw:
        return set()

    # JSON list string: ["name","email"]
    if isinstance(raw, str) and raw.strip().startswith("["):
        try:
            return set(f.strip() for f in json.loads(raw))
        except Exception:
            return set()

    # CSV string: "name, email ,contactNo"
    return set(f.strip() for f in raw.split(",") if f.strip())











@router.delete("/astro_delete/delete/{astro_id}")
def delete_astrologer(
    astro_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),
):
    if not soft_delete_astrologer(db, astro_id):
        raise HTTPException(status_code=404, detail="Astrologer not found")

    return {"detail": "deleted"}



# ==================== Customer ================================ #

@router.get("/customer_list/list", response_model=dict)
def list_customers(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),

    id: Optional[str] = None,
    name: Optional[str] = None,
    contact_no: Optional[str] = None,

    user=Depends(require_permissions(CUSTOMER_VIEW)),

    is_online: Optional[bool] = Query(None),
    is_deleted: Optional[bool] = Query(
        None,
        description="true = deleted, false = active"
    ),

    date_from: Optional[date] = None,
    date_to: Optional[date] = None,

    db: Session = Depends(get_db),
):

    filters = []

    # ✅ QUERY: Now also selecting User.is_deleted
    query = (
        db.query(
            CustomerDetail,
            func.coalesce(UserWallet.amount, 0).label("wallet_amount"),
            User.is_deleted.label("is_deleted")  # 🔥 ADD THIS
        )
        .join(User, User.id == CustomerDetail.user_id)
        .outerjoin(
            UserWallet,
            (UserWallet.user_id == CustomerDetail.user_id)
            & (UserWallet.is_active == True)
            & (UserWallet.is_delete == False)
        )
    )

    # ✅ DELETE FILTER
    if is_deleted is not None:
        filters.append(User.is_deleted == is_deleted)

    if id:
        filters.append(CustomerDetail.id == id)

    if name:
        filters.append(CustomerDetail.name.ilike(f"%{name}%"))

    if contact_no:
        filters.append(CustomerDetail.contact_no.ilike(f"%{contact_no}%"))

    if is_online is not None:
        filters.append(CustomerDetail.is_online == is_online)

    if date_from and date_to:
        filters.append(
            CustomerDetail.created_at.between(
                datetime.combine(date_from, datetime.min.time()),
                datetime.combine(date_to, datetime.max.time())
            )
        )
    elif date_from:
        filters.append(
            CustomerDetail.created_at >= datetime.combine(
                date_from, datetime.min.time()
            )
        )
    elif date_to:
        filters.append(
            CustomerDetail.created_at <= datetime.combine(
                date_to, datetime.max.time()
            )
        )

    query = query.filter(*filters)

    offset = (page - 1) * size
    total = query.count()

    records = (
        query
        .order_by(CustomerDetail.created_at.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    result = []

    # ✅ NOW UNPACK 3 VALUES instead of 2
    for customer, wallet_amount, user_is_deleted in records:
        customer_data = (
            CustomerDetailResponse
            .model_validate(customer)
            .model_dump()
        )

        customer_data["walletAmount"] = float(wallet_amount or 0.0)
        customer_data["is_deleted"] = user_is_deleted  # 🔥 ADD THIS

        result.append(customer_data)

    return {
        "meta": {
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size
        },
        "details": result
    }




@router.patch("/customerdetails_patch/{user_id}", response_model=CustomerDetailResponse)
def update_customer_detail(
    user_id: str,
    name: str | None = Form(None),
    email: str | None = Form(None),
    contact_no: str | None = Form(None),
    birth_date: str | None = Form(None),
    birth_time: str | None = Form(None),
    profile: str | None = Form(None),
    birth_place: str | None = Form(None),
    address_line1: str | None = Form(None),
    address_line2: str | None = Form(None),
    location: str | None = Form(None),
    pincode: int | None = Form(None),
    gender: str | None = Form(None),
    country_code: str | None = Form(None),
    profile_pic: UploadFile | None = File(None),
    current_user = Depends(require_permissions(CUSTOMER_VIEW)),
    db: Session = Depends(get_db),
):
    customer = db.query(CustomerDetail).filter(CustomerDetail.user_id == user_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer detail not found")

    # ---------- PHONE NUMBER VALIDATION ----------
    if contact_no:
        if not contact_no.isdigit():
            raise HTTPException(status_code=400, detail="Phone number must contain only digits")

        if len(contact_no) != 10:
            raise HTTPException(status_code=400, detail="Phone number must be exactly 10 digits")

        existing_phone = db.query(CustomerDetail).filter(
            CustomerDetail.contact_no == contact_no,
            CustomerDetail.user_id != user_id
        ).first()
        if existing_phone:
            raise HTTPException(status_code=400, detail="Phone number already exists")

    # ---------- OPTIONAL PROFILE IMAGE UPDATE ----------
    if profile_pic and isinstance(profile_pic, UploadFile) and profile_pic.filename:
        customer.profile_image = save_file(profile_pic)

    # ---------- PARTIAL UPDATE ----------
    update_data = {
        "name": name,
        "email": email,
        "contact_no": contact_no,
        "birth_date": birth_date,
        "birth_time": birth_time,
        "profile": profile,
        "birth_place": birth_place,
        "address_line1": address_line1,
        "address_line2": address_line2,
        "location": location,
        "pincode": pincode,
        "gender": gender,
        "country_code": country_code,
    }

    for field, value in update_data.items():
        if value is not None:
            if field == "birth_date":
                try:
                    value = datetime.strptime(value, "%Y-%m-%d").date()
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid date format (YYYY-MM-DD expected)")
            setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    return CustomerDetailResponse.model_validate(customer)




@router.delete("/customer_delete/{user_id}")
def delete_customer(user_id: str, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(404, "User not found")

    if user.is_deleted:
        return {"detail": "Already deleted"}

    user.is_deleted = True
    user.is_active = False

    customer = db.query(CustomerDetail).filter(
        CustomerDetail.user_id == user_id
    ).first()

    if customer:
        customer.deleted_at = datetime.now(india_tz)

    db.commit()

    return {"detail": "Deleted successfully"}

@router.put("/customer_reactivate/{user_id}")
def reactivate_customer(user_id: str, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(404, "User not found")

    if not user.is_deleted:
        return {"detail": "Already active"}

    user.is_deleted = False
    user.is_active = True

    customer = db.query(CustomerDetail).filter(
        CustomerDetail.user_id == user_id
    ).first()

    if customer:
        customer.deleted_at = None

    db.commit()

    return {"detail": "Reactivated successfully"}



# ================== Users ===================================== #

# @router.get("/user/list/", response_model=dict)
# def list_users(
#     page: int = Query(1, ge=1),
#     size: int = Query(20, ge=1, le=500),
#     role: str | None = None,
#     id: str | None = None,
#     name: str | None = None,
#     phone: str | None = None,
#     date_from: date | None = None,
#     date_to: date | None = None,
#     db: Session = Depends(get_db),
# ):
#     q = db.query(User).filter(User.is_deleted == False)
#
#     # 👉 Apply filters
#     if id:
#         q = q.filter(User.id == id)
#     if role:
#         q = q.filter(User.role == role)
#     if name:
#         q = q.filter(User.name.ilike(f"%{name}%"))
#     if phone:
#         q = q.filter(User.contactNo.ilike(f"%{phone}%"))
#     if date_from:
#         q = q.filter(User.lastSeen >= date_from)
#     if date_to:
#         q = q.filter(User.lastSeen <= date_to)
#
#     total = q.count()
#     users = q.order_by(User.id.desc()).offset((page - 1) * size).limit(size).all()
#
#     return {
#         "meta": make_meta(total, page, size),
#         "items": [UserResponse.model_validate(u).model_dump() for u in users]
#     }
#
#
# @router.put("/user/{user_id}", response_model=UserResponse)
# def update_user(
#     user_id: str,
#     name: str | None = Form(None),
#     gender: str | None = Form(None),
#     contactNo: str | None = Form(None),
#     countryCode: str | None = Form(None),
#     is_active: bool | None = Form(None),
#     admin=Depends(admin_required),
#     db: Session = Depends(get_db),
# ):
#     user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
#     if not user:
#         raise HTTPException(status_code=404, detail="User not found")
#
#     if name is not None: user.name = name
#     if gender is not None: user.gender = gender
#     if contactNo is not None: user.contactNo = contactNo
#     if countryCode is not None: user.countryCode = countryCode
#     if is_active is not None: user.is_active = bool(is_active)
#
#     db.commit()
#     db.refresh(user)
#     return UserResponse.model_validate(user)
#
# @router.delete("/user/{user_id}")
# def delete_user(user_id: str, db: Session = Depends(get_db),admin=Depends(admin_required)):
#     user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
#     if not user:
#         raise HTTPException(status_code=404, detail="User not found")
#     user.is_deleted = True
#     user.is_active = False
#     db.commit()
#     return {}

ALLOWED_TYPES = ["chat", "audio_call", "video_call"]
@router.get("/wallet/transactions", response_model=dict)
def list_wallet_transactions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),
    transaction_type: str | None = Query(None),
    is_credit: bool | None = Query(None),
    from_user_id: str | None = Query(None),
    to_user_id: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    search: str | None = Query(None, description="Search by user name, transaction ID, or amount"),
    db: Session = Depends(get_db),
    user=Depends(require_permissions(WALLET_VIEW)),
):
    filters = []

    if transaction_type:
        filters.append(
            WalletTransaction.transaction_type.ilike(f"%{transaction_type}%")
        )

    if is_credit is not None:
        filters.append(WalletTransaction.is_credit == is_credit)

    if from_user_id:
        filters.append(WalletTransaction.from_user_id == from_user_id)

    if to_user_id:
        filters.append(WalletTransaction.to_user_id == to_user_id)

    if date_from:
        filters.append(WalletTransaction.created_at >= date_from)

    if date_to:
        filters.append(WalletTransaction.created_at <= date_to)

    # -------------------------
    # ✅ SEARCH BAR LOGIC
    # -------------------------
    if search:
        search_term = search.strip()

        matching_user_ids = (
            db.query(User.id)
            .filter(User.name.ilike(f"%{search_term}%"))
            .all()
        )
        user_id_list = [u[0] for u in matching_user_ids]

        matching_astro_user_ids = (
            db.query(AstrologerDetail.user_id)
            .filter(AstrologerDetail.name.ilike(f"%{search_term}%"))
            .all()
        )
        astro_user_id_list = [a[0] for a in matching_astro_user_ids]

        all_matched_ids = list(set(user_id_list + astro_user_id_list))

        search_conditions = []

        if all_matched_ids:
            search_conditions.append(
                WalletTransaction.from_user_id.in_(all_matched_ids)
            )
            search_conditions.append(
                WalletTransaction.to_user_id.in_(all_matched_ids)
            )

        try:
            tx_id = int(search_term)
            search_conditions.append(WalletTransaction.id == tx_id)
        except ValueError:
            pass

        try:
            amount_val = float(search_term)
            search_conditions.append(WalletTransaction.amount == amount_val)
        except ValueError:
            pass

        search_conditions.append(
            WalletTransaction.status.ilike(f"%{search_term}%")
        )
        search_conditions.append(
            WalletTransaction.transaction_type.ilike(f"%{search_term}%")
        )
        search_conditions.append(
            WalletTransaction.from_user_id.ilike(f"%{search_term}%")
        )
        search_conditions.append(
            WalletTransaction.to_user_id.ilike(f"%{search_term}%")
        )

        if search_conditions:
            filters.append(or_(*search_conditions))

    # -------------------------
    # PAGINATION
    # -------------------------
    offset = (page - 1) * size

    query = db.query(WalletTransaction).filter(
        WalletTransaction.transaction_type.in_(ALLOWED_TYPES)
    )

    for f in filters:
        query = query.filter(f)

    total = query.count()

    transactions = (
        query.order_by(WalletTransaction.created_at.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    if not transactions:
        return {
            "meta": make_meta(total, page, size),
            "transactions": [],
        }

    # =========================================
    # ✅ BUILD NAME CACHE (2 QUERIES ONLY)
    # =========================================
    all_user_ids = set()
    for tx in transactions:
        if tx.from_user_id:
            all_user_ids.add(tx.from_user_id)
        if tx.to_user_id:
            all_user_ids.add(tx.to_user_id)

    name_cache = {}

    if all_user_ids:
        users = (
            db.query(User.id, User.name)
            .filter(User.id.in_(all_user_ids))
            .all()
        )
        for u in users:
            if u.name:
                name_cache[u.id] = u.name

    missing_ids = all_user_ids - set(name_cache.keys())

    if missing_ids:
        astrologers = (
            db.query(AstrologerDetail.user_id, AstrologerDetail.name)
            .filter(AstrologerDetail.user_id.in_(missing_ids))
            .all()
        )
        for a in astrologers:
            if a.name:
                name_cache[a.user_id] = a.name

    # =========================================
    # ✅ GET ASTROLOGER USER IDs (1 query)
    # =========================================
    astrologer_ids = set()
    if all_user_ids:
        astro_records = (
            db.query(AstrologerDetail.user_id)
            .filter(AstrologerDetail.user_id.in_(all_user_ids))
            .all()
        )
        astrologer_ids = {a[0] for a in astro_records}

    # =========================================
    # ✅ BUILD RESPONSE (with calculated astrologer_amount)
    # =========================================
    result = []

    for tx in transactions:
        # ✅ Calculate astrologer_amount dynamically
        astrologer_amount = 0.0

        # Case 1: Money going TO astrologer (credit for astrologer)
        if tx.to_user_id in astrologer_ids:
            astrologer_amount = float(tx.amount)

        # Case 2: Money coming FROM astrologer (debit/payout)
        elif tx.from_user_id in astrologer_ids:
            astrologer_amount = float(tx.amount)

        result.append(
            WalletTransactionResponse.model_validate(
                {
                    **tx.__dict__,
                    "fromUserName": name_cache.get(tx.from_user_id),
                    "toUserName": name_cache.get(tx.to_user_id),
                    "astrologer_amount": astrologer_amount,
                }
            ).model_dump(by_alias=True)
        )

    return {
        "meta": make_meta(total, page, size),
        "transactions": result,
    }



@router.put("/withdraw_request_update/{withdraw_id}/approve", response_model=dict)
def approve_withdraw(
    withdraw_id: str,
    current_user=Depends(require_permissions(WITHDRAWAL_MANAGE)),
    db: Session = Depends(get_db)
):
    try:
        withdrawal = (
            db.query(WithdrawalRequest)
            .filter(WithdrawalRequest.id == withdraw_id)
            .with_for_update()
            .first()
        )

        if not withdrawal:
            raise HTTPException(404, "Withdrawal request not found")

        if withdrawal.status != WithdrawStatus.pending:
            raise HTTPException(400, "Invalid withdrawal status")

        wallet = (
            db.query(AstrologerWallet)
            .filter(AstrologerWallet.astrologer_id == withdrawal.astrologer_id)
            .with_for_update()
            .first()
        )

        if not wallet:
            raise HTTPException(404, "Wallet not found")

        # ---- 30% PLATFORM ----
        platform_percent = 30.0
        platform_amount = round(withdrawal.amount * 0.30, 2)

        remaining = withdrawal.amount - platform_amount

        # ---- 10% TDS ----
        tds_percent = 10.0
        tds_amount = round(remaining * 0.10, 2)

        payable_amount = round(remaining - tds_amount, 2)

        withdrawal.platform_percent = platform_percent
        withdrawal.platform_amount = platform_amount
        withdrawal.tds_percent = tds_percent
        withdrawal.tds_amount = tds_amount
        withdrawal.payable_amount = payable_amount
        withdrawal.status = WithdrawStatus.approved

        if wallet.blocked_amount < withdrawal.amount:
            raise HTTPException(400, "Blocked balance mismatch")

        # 🔧 AUTO FIX FOR OLD DATA
        if wallet.blocked_amount < withdrawal.amount:
            wallet.blocked_amount = withdrawal.amount

        wallet.blocked_amount -= withdrawal.amount

        db.add(WalletTransaction(
            amount=withdrawal.amount,
            astrologer_amount=payable_amount,
            transaction_type="withdraw_approved",
            is_credit=False,
            status="success",
            reason="Withdrawal approved | 30% platform | 10% TDS"
        ))

        db.commit()
        db.refresh(withdrawal)

        return {
            "message": "Withdrawal approved successfully",
            "withdraw_id": withdrawal.id,
            "platform_fee": platform_amount,
            "tds_percent": tds_percent,
            "tds_amount": tds_amount,
            "payable_amount": payable_amount
        }

    except Exception:
        db.rollback()
        raise





@router.put("/withdraw_request/{withdraw_id}/complete", response_model=dict)
def complete_withdrawal(
    withdraw_id: str,
    status: Literal["success", "failed", "rejected"],
    user=Depends(require_permissions(WITHDRAWAL_MANAGE)),
    db: Session = Depends(get_db)
):
    withdrawal = (
        db.query(WithdrawalRequest)
        .filter(WithdrawalRequest.id == withdraw_id)
        .with_for_update()
        .first()
    )

    if not withdrawal:
        raise HTTPException(404, "Request not found")

    if withdrawal.status != WithdrawStatus.approved:
        raise HTTPException(400, "Request must be approved first")

    wallet = (
        db.query(AstrologerWallet)
        .filter(AstrologerWallet.astrologer_id == withdrawal.astrologer_id)
        .with_for_update()
        .first()
    )

    if status == "success":
        # ✅ MONEY ALREADY DEDUCTED AT REQUEST
        withdrawal.status = WithdrawStatus.success

    elif status in ["failed", "rejected"]:
        # ✅ REFUND FULL AMOUNT BACK TO WALLET
        wallet.amount += withdrawal.amount
        withdrawal.status = WithdrawStatus.rejected

    db.commit()
    db.refresh(withdrawal)

    return {
        "message": f"Withdrawal {status}",
        "refunded_amount": withdrawal.amount if status != "success" else 0,
        "tds_percent": withdrawal.tds_percent,
        "requested_amount": withdrawal.amount,
        "payable_amount": withdrawal.payable_amount
    }



@router.get("/withdraw/list", response_model=dict)
def list_withdrawals(
    user=Depends(require_permissions(WITHDRAWAL_MANAGE)),

    status: Literal["pending", "approved", "rejected", "failed","success"] = "pending",

    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),

    # ✅ NEW DATE FILTERS
    from_date: date | None = Query(None, description="YYYY-MM-DD"),
    to_date: date | None = Query(None, description="YYYY-MM-DD"),

    db: Session = Depends(get_db)
):
    skip = (page - 1) * size

    query = (
        db.query(
            WithdrawalRequest.id,
            WithdrawalRequest.astrologer_id,
            WithdrawalRequest.amount,
            WithdrawalRequest.platform_amount,  # ✅ ADDED
            WithdrawalRequest.tds_amount,  # ✅ ADDED
            WithdrawalRequest.payable_amount,  # ✅ ADDED
            WithdrawalRequest.status,
            WithdrawalRequest.created_at,
            AstrologerDetail.name.label("astrologer_name"),
            User.contactNo.label("contact_no"),
            User.email
        )
        .join(
            AstrologerDetail,
            AstrologerDetail.astro_id == WithdrawalRequest.astrologer_id
        )
        .join(
            User,
            User.id == AstrologerDetail.user_id
        )
        .filter(WithdrawalRequest.status == status)
    )

    # ---------------- DATE RANGE FILTER ----------------
    if from_date and to_date:
        start_dt = datetime.combine(from_date, datetime.min.time())
        end_dt = datetime.combine(to_date, datetime.max.time())

        query = query.filter(
            WithdrawalRequest.created_at.between(start_dt, end_dt)
        )

    elif from_date:
        start_dt = datetime.combine(from_date, datetime.min.time())
        query = query.filter(WithdrawalRequest.created_at >= start_dt)

    elif to_date:
        end_dt = datetime.combine(to_date, datetime.max.time())
        query = query.filter(WithdrawalRequest.created_at <= end_dt)

    # ---------------- PAGINATION ----------------
    total = query.count()

    data = (
        query
        .order_by(WithdrawalRequest.created_at.desc())
        .offset(skip)
        .limit(size)
        .all()
    )

    # 👉 Convert Row objects to dict
    withdrawals = [dict(row._mapping) for row in data]

    return {
        "page": page,
        "size": size,
        "total": total,
        "withdrawals": withdrawals
    }



# ➤ Get Categories with Search + Pagination
@router.get("/categoriest/list", response_model=list[CategoryResponse])
def get_categories(
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),

    search: str | None = Query(None, description="Search category name"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
):
    query = db.query(AstrologerCategory).filter(AstrologerCategory.isDelete == False)

    # Search filter (case-insensitive)
    if search:
        query = query.filter(
            func.lower(AstrologerCategory.name).like(f"%{search.lower()}%")
        )

    categories = (
        query
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return categories




# ➤ Update Category with Duplicate Check
@router.put("/category_update/update/{id}", response_model=CategoryResponse)
def update_category(
    id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    category = db.query(AstrologerCategory).filter_by(id=id, isDelete=False).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    # Duplicate check if updating name
    if payload.name:
        exist = db.query(AstrologerCategory).filter(
            func.lower(AstrologerCategory.name) == payload.name.lower(),
            AstrologerCategory.id != id,
            AstrologerCategory.isDelete == False
        ).first()
        if exist:
            raise HTTPException(status_code=400, detail="Category name already exists")

        category.name = payload.name

    if payload.isActive is not None:
        category.isActive = payload.isActive

    db.commit()
    db.refresh(category)
    return category

# ➤ Soft Delete Category
@router.delete("/category_del/delete/{id}")
def delete_category(
    id: int,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    category = db.query(AstrologerCategory).filter_by(id=id, isDelete=False).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    category.isDelete = True
    category.isActive = False
    db.commit()

    return {"message": "Deleted successfully"}

# ➤ Activate / Deactivate Category sabka same ho ajyega
@router.patch("/categories_toggle/{id}/toggle")
def toggle_category(
    id: int,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    category = db.query(AstrologerCategory).filter_by(id=id, isDelete=False).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    category.isActive = not category.isActive
    db.commit()

    return {
        "message": "Status updated",
        "isActive": category.isActive
    }


# Define field classification used across routers
TEXT_FIELDS = [
    "name", "email", "contactNo", "countryCode", "primarySkill",
    "astrologerCategoryId", "languageKnown", "experienceInYears",
    "currentCity", "highestQualification", "learnAstrology",
    "instaProfileLink", "facebookProfileLink", "linkedInProfileLink",
    "youtubeChannelLink", "websiteProfileLink", "loginBio",
    "aadhaarNumber", "panNumber", "bankName", "accountNumber",
    "ifscCode", "upiId"
]

IMAGE_FIELDS = [
    "aadhaarFront", "aadhaarBack", "panCardImage", "bankPassbookImage",
    "cancelledChequeImage", "bankStatementImage", "profileImage"
]

# The cleaned endpoint




# Define the upload directory
BASE_DIR = Path(__file__).resolve().parents[2]   # Adjust depending on your structure
UPLOAD_DIR = BASE_DIR / "static" / "uploads" / "banner"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

def save_image(file: UploadFile, prefix="banner1"):
    ext = Path(file.filename).suffix
    filename = f"{prefix}_{uuid.uuid4().hex}{ext}"
    filepath = UPLOAD_DIR / filename

    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return f"/static/uploads/banner/{filename}"


@router.get("/banners/list", response_model=List[Banner1Out])
def list_banners(db: Session = Depends(get_db)):
    user=Depends(require_permissions(BANNER_VIEW))
    return db.query(Banner1).order_by(Banner1.created_at.desc()).all()



# --------------------------
# POST - Create Banner1 (Admin Only)
# --------------------------
@router.post(
    "/create_banner/add",
    response_model=Banner1Out,
    dependencies=[Depends(require_permissions(ASTROLOGER_VIEW))]
)
async def create_banner(
    title: str = Form(...),
    description: str = Form(None),
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not image.content_type.startswith("image"):
        raise HTTPException(400, "File must be an image")

    image_url = save_image(image)

    banner = Banner1(
        title=title,
        description=description,
        image_url=image_url,
        status=True
    )
    db.add(banner)
    db.commit()
    db.refresh(banner)
    return banner


# --------------------------
# PUT - Update Banner
# --------------------------
@router.put(
    "/banner_list_single_update/{banner_id}",
    response_model=Banner1Out,
    dependencies=[Depends(require_permissions(ASTROLOGER_VIEW))]
)
async def update_banner(
    banner_id: str,
    title: str = Form(...),
    description: str = Form(None),
    status: bool = Form(...),
    image: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    banner = db.query(Banner1).filter(Banner1.id == banner_id).first()
    if not banner:
        raise HTTPException(404, "Banner not found")

    banner.title = title
    banner.description = description
    banner.status = status

    if image:
        if not image.content_type.startswith("image"):
            raise HTTPException(400, "File must be an image")
        banner.image_url = save_image(image)

    db.commit()
    db.refresh(banner)
    return banner


# --------------------------
# DELETE - Delete Banner
# --------------------------
@router.delete("/banner_list_single/{banner_id}")
def delete_banner(
    banner_id: str,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    banner = db.query(Banner1).filter(Banner1.id == banner_id).first()
    if not banner:
        raise HTTPException(404, "Banner not found")

    db.delete(banner)
    db.commit()

    return {
        "success": True,
        "message": "Banner deleted"
    }

#chat

from datetime import datetime, timedelta, date
from sqlalchemy import func, desc, asc
from fastapi import Depends
from sqlalchemy.orm import Session

@router.get("/dashboard-stats")
def admin_dashboard_stats(
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),
):
    today = date.today()
    since_24h = datetime.utcnow() - timedelta(hours=24)

    # ---------------- USERS ----------------
    total_users = db.query(User).filter(User.is_deleted == False).count()

    astrologers = (
        db.query(AstrologerDetail)
        .filter(AstrologerDetail.isDelete == False)
        .count()
    )

    # ---------------- CHAT DATA ----------------
    total_rooms = db.query(ChatRoom).count()
    total_messages = db.query(ChatMessage).count()

    unread_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.is_read == False)
        .count()
    )

    active_chats = (
        db.query(ChatRoom.id)
        .join(ChatMessage)
        .filter(ChatMessage.created_at >= since_24h)
        .distinct()
        .count()
    )

    # ---------------- SESSIONS ----------------
    sessions_today = (
        db.query(SessionRequest)
        .filter(func.date(SessionRequest.created_at) == today)
        .count()
    )

    # ---------------- WALLET / REVENUE ----------------
    total_revenue = (
        db.query(func.coalesce(func.sum(WalletTransaction.amount), 0))
        .filter(
            WalletTransaction.is_credit == True,
            WalletTransaction.status == "success"
        )
        .scalar()
    )

    today_revenue = (
        db.query(func.coalesce(func.sum(WalletTransaction.amount), 0))
        .filter(
            WalletTransaction.is_credit == True,
            WalletTransaction.status == "success",
            func.date(WalletTransaction.created_at) == today
        )
        .scalar()
    )

    total_wallet_debit = (
        db.query(func.coalesce(func.sum(WalletTransaction.amount), 0))
        .filter(
            WalletTransaction.is_credit == False,
            WalletTransaction.status == "success"
        )
        .scalar()
    )

    # ---------------- WITHDRAWALS (RENEWAL / PAYOUT DATA) ----------------
    total_withdrawals = (
        db.query(func.coalesce(func.sum(WithdrawalRequest.amount), 0))
        .filter(WithdrawalRequest.status == "approved")
        .scalar()
    )

    pending_withdrawals = (
        db.query(WithdrawalRequest)
        .filter(WithdrawalRequest.status == "pending")
        .count()
    )

    # ---------------- GROWTH RATE (simple logic) ----------------





    return {
        # USERS
        "total_users": total_users,
        "astrologers": astrologers,

        # CHAT
        "total_rooms": total_rooms,
        "total_messages": total_messages,
        "unread_messages": unread_messages,
        "active_chats": active_chats,

        # SESSIONS
        "sessions_today": sessions_today,

        # REVENUE
        "total_revenue": float(total_revenue),
        "today_revenue": float(today_revenue),
        "total_wallet_debit": float(total_wallet_debit),

        # WITHDRAWALS / RENEWAL DATA
        "total_withdrawals": float(total_withdrawals),
        "pending_withdrawals": pending_withdrawals


    }



@router.get("/chat/chat_message_room")
def chat_history(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),

    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),

    astrologer_user_id: Optional[str] = Query(None),
    customer_user_id: Optional[str] = Query(None),
    astrologer_name: Optional[str] = Query(None),
    customer_name: Optional[str] = Query(None),

    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
):
    offset = (page - 1) * size

    # -------------------------
    # BASE ROOM QUERY
    # -------------------------
    room_query = (
        db.query(ChatRoom)
        .join(ChatMessage, ChatMessage.room_id == ChatRoom.id)
    )

    # -------------------------
    # APPLY FILTERS
    # -------------------------
    if astrologer_user_id:
        room_query = room_query.filter(
            ChatRoom.astrologer_user_id == astrologer_user_id
        )

    if customer_user_id:
        room_query = room_query.filter(
            ChatRoom.customer_user_id == customer_user_id
        )

    if astrologer_name:
        astro_user_ids = (
            db.query(AstrologerDetail.user_id)
            .filter(AstrologerDetail.name.ilike(f"%{astrologer_name}%"))
            .all()
        )

        astro_user_id_list = [a[0] for a in astro_user_ids]

        if astro_user_id_list:
            room_query = room_query.filter(
                ChatRoom.astrologer_user_id.in_(astro_user_id_list)
            )
        else:
            return {
                "page": page,
                "size": size,
                "total_conversations": 0,
                "conversations": [],
            }

    if customer_name:
        customer_user_ids = (
            db.query(User.id)
            .filter(User.name.ilike(f"%{customer_name}%"))
            .all()
        )

        customer_id_list = [c[0] for c in customer_user_ids]

        if customer_id_list:
            room_query = room_query.filter(
                ChatRoom.customer_user_id.in_(customer_id_list)
            )
        else:
            return {
                "page": page,
                "size": size,
                "total_conversations": 0,
                "conversations": [],
            }

    if from_date:
        room_query = room_query.filter(
            ChatMessage.created_at >= datetime.combine(from_date, datetime.min.time())
        )

    if to_date:
        room_query = room_query.filter(
            ChatMessage.created_at <= datetime.combine(to_date, datetime.max.time())
        )

    # -------------------------
    # TOTAL CONVERSATIONS
    # -------------------------
    total_conversations = room_query.distinct(ChatRoom.id).count()

    # -------------------------
    # ORDER BY LATEST MESSAGE
    # -------------------------
    room_query = room_query.with_entities(
        ChatRoom,
        func.max(ChatMessage.created_at).label("last_msg_time")
    ).group_by(ChatRoom.id)

    rooms = (
        room_query
        .order_by(func.max(ChatMessage.created_at).desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    if not rooms:
        return {
            "page": page,
            "size": size,
            "total_conversations": total_conversations,
            "conversations": [],
        }

    # =========================================
    # STEP 1: COLLECT ROOM IDS
    # =========================================
    room_ids = [room.id for room, _ in rooms]

    all_user_ids = set()

    for room, _ in rooms:
        if room.astrologer_user_id:
            all_user_ids.add(room.astrologer_user_id)

        if room.customer_user_id:
            all_user_ids.add(room.customer_user_id)

    # =========================================
    # FETCH ALL MESSAGES
    # =========================================
    msg_query = (
        db.query(ChatMessage)
        .filter(ChatMessage.room_id.in_(room_ids))
    )

    if from_date:
        msg_query = msg_query.filter(
            ChatMessage.created_at >= datetime.combine(from_date, datetime.min.time())
        )

    if to_date:
        msg_query = msg_query.filter(
            ChatMessage.created_at <= datetime.combine(to_date, datetime.max.time())
        )

    all_messages = msg_query.order_by(ChatMessage.created_at.asc()).all()

    for m in all_messages:
        if m.sender_user_id:
            all_user_ids.add(m.sender_user_id)

        if m.receiver_user_id:
            all_user_ids.add(m.receiver_user_id)

    # =========================================
    # NAME CACHE
    # =========================================
    name_cache = {}

    if all_user_ids:
        users = (
            db.query(User.id, User.name)
            .filter(User.id.in_(all_user_ids))
            .all()
        )

        for u in users:
            if u.name:
                name_cache[u.id] = u.name

    missing_ids = all_user_ids - set(name_cache.keys())

    if missing_ids:
        astrologers = (
            db.query(AstrologerDetail.user_id, AstrologerDetail.name)
            .filter(AstrologerDetail.user_id.in_(missing_ids))
            .all()
        )

        for a in astrologers:
            if a.name:
                name_cache[a.user_id] = a.name

    def get_name(user_id: str):
        if not user_id:
            return None
        return name_cache.get(user_id)

    # =========================================
    # GROUP MESSAGES BY ROOM
    # =========================================
    messages_by_room = {}

    for m in all_messages:
        if m.room_id not in messages_by_room:
            messages_by_room[m.room_id] = []

        messages_by_room[m.room_id].append(m)

    # =========================================
    # BUILD RESPONSE
    # =========================================
    conversations = []

    for room, last_msg_time in rooms:

        messages = messages_by_room.get(room.id, [])

        chat_history = []

        for m in messages:
            chat_history.append({
                "message_id": m.id,
                "room_id": m.room_id,
                "sender_user_id": m.sender_user_id,
                "receiver_user_id": m.receiver_user_id,
                "sender_name": m.sender_name or get_name(m.sender_user_id),
                "receiver_name": m.receiver_name or get_name(m.receiver_user_id),
                "content": m.content,
                "metadata": m.meta_data,
                "is_read": m.is_read,
                "created_at": m.created_at,
            })

        last_message = messages[-1] if messages else None

        conversations.append({
            "room_id": room.id,

            "customer_user_id": room.customer_user_id,
            "customer_name": get_name(room.customer_user_id),

            "astrologer_user_id": room.astrologer_user_id,
            "astrologer_name": get_name(room.astrologer_user_id),

            "astrologer_id": room.astrologer_id,

            "current_session_type": room.current_session_type,
            "current_session_status": "accepted" if messages else room.current_session_status,

            "created_at": room.created_at,

            "total_messages": len(messages),

            "last_message": {
                "message_id": last_message.id,
                "content": last_message.content,
                "sender_user_id": last_message.sender_user_id,
                "sender_name": last_message.sender_name or get_name(last_message.sender_user_id),
                "receiver_user_id": last_message.receiver_user_id,
                "receiver_name": last_message.receiver_name or get_name(last_message.receiver_user_id),
                "created_at": last_message.created_at,
            } if last_message else None,

            "chat_history": chat_history,
        })

    return {
        "page": page,
        "size": size,
        "total_conversations": total_conversations,
        "conversations": conversations,
    }


@router.get("/reviews", response_model=List[AdminReviewResponse])
def get_all_reviews(
    db: Session = Depends(get_db),
    user = Depends(require_permissions(ASTROLOGER_VIEW)),

    # Pagination
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),

    # Ordering
    order_by: Literal["created_at", "rating"] = "created_at",
    order_dir: Literal["asc", "desc"] = "desc",

    # Date filter
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
):
    offset = (page - 1) * size
    results: List[AdminReviewResponse] = []

    # ---------------- DATE FILTER ----------------
    def apply_date_filter(query, model):
        if from_date:
            query = query.filter(
                model.created_at >= datetime.combine(from_date, datetime.min.time())
            )
        if to_date:
            query = query.filter(
                model.created_at <= datetime.combine(to_date, datetime.max.time())
            )
        return query

    # ---------------- USER REVIEWS ----------------
    reviews = db.query(UserReview).filter(
        UserReview.astrologerId == astrologer_detail
    ).all()

    user_reviews_q = db.query(UserReview)

    user_reviews = user_reviews_q.all()

    for r in user_reviews:
        results.append(AdminReviewResponse(
            id=r.id,
            user_id=r.userId,
            user_name=r.user.name if r.user else None,
            astrologer_id=r.astrologerId,
            astrologer_name=r.astrologer.name if r.astrologer else None,
            rating=r.rating,
            review=r.review,
            reply=r.reply,
            is_active=r.isActive,
            is_deleted=r.isDelete,
            is_public=r.isPublic,
            created_at=r.created_at,
            updated_at=r.updated_at
        ))

    # ---------------- RATINGS ----------------
    ratings_q = (
        db.query(Rating)
        .filter(Rating.is_deleted == False)
    )

    ratings_q = apply_date_filter(ratings_q, Rating)

    ratings = ratings_q.all()

    for r in ratings:
        results.append(AdminReviewResponse(
            id=r.id,
            user_id=r.userId,
            user_name=r.user.name if r.user else None,
            astrologer_id=r.astrologerId,
            astrologer_name=r.astrologer.name if r.astrologer else None,
            rating=r.rating,
            review=r.review,
            reply=r.reply,
            is_active=r.isActive,
            is_deleted=r.isDelete,
            is_public=r.isPublic,
            created_at=r.created_at,
            updated_at=r.updated_at
        ))

    # ---------------- ORDERING ----------------
    reverse = order_dir == "desc"

    if order_by == "rating":
        results.sort(key=lambda x: x.rating or 0, reverse=reverse)
    else:
        results.sort(
            key=lambda x: x.created_at or datetime.min,
            reverse=reverse
        )

    # ---------------- PAGINATION ----------------
    total = len(results)
    paginated_results = results[offset: offset + size]

    return paginated_results

@router.get("/session-requests")
def get_session_requests(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    status: Optional[List[SessionStatus]] = Query(None),
    session_type: Optional[List[SessionType]] = Query(None),

    db: Session = Depends(get_db),
    user=Depends(require_permissions(SESSION_VIEW)),
):
    offset = (page - 1) * limit

    query = (
        db.query(SessionRequest)
        .join(SessionRequest.user, isouter=True)
        .join(SessionRequest.astrologer, isouter=True)
    )

    if search:
        search_value = f"%{search.lower()}%"
        query = query.filter(
            or_(
                func.lower(SessionRequest.room_id).like(search_value),
                func.lower(SessionRequest.status.cast(String)).like(search_value),
                func.lower(SessionRequest.session_type.cast(String)).like(search_value),
                func.lower(User.name).like(search_value),
                func.lower(AstrologerDetail.name).like(search_value),
            )
        )

    if status:
        query = query.filter(SessionRequest.status.in_(status))

    if session_type:
        query = query.filter(SessionRequest.session_type.in_(session_type))

    total = query.count()

    records = (
        query
        .order_by(SessionRequest.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    data = []

    for r in records:

        session_type_value = (
            r.session_type.value if hasattr(r.session_type, "value") else str(r.session_type)
        )

        current_status = (
            r.status.value if hasattr(r.status, "value") else str(r.status)
        )

        # FIXED: All sessions show exactly 10 minutes
        duration = 10

        # Astrologer Rate
        astro_rate = 0
        if r.astrologer:
            if session_type_value == "chat":
                astro_rate = float(r.astrologer.chatCharge or 0)
            elif session_type_value == "audio_call":
                astro_rate = float(r.astrologer.audioCallCharge or 0)
            elif session_type_value == "video_call":
                astro_rate = float(r.astrologer.videoCallCharge or 0)

        amount = astro_rate  # You said don't change amount

        data.append({
            "id": r.id,
            "room_id": r.room_id,
            "session_type": session_type_value,
            "status": current_status,

            "user_id": r.user_id,
            "user_name": r.user.name if r.user else r.user_name,

            "astrologer_id": r.astrologer_id,
            "astrologer_name": r.astrologer.name if r.astrologer else None,

            "astro_rate": astro_rate,
            "duration": duration,    # Always 10 minutes
            "amount": amount,

            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "next_page": page + 1 if (page * limit) < total else None,
        "prev_page": page - 1 if page > 1 else None,
        "filters": {
            "status": [s.value for s in status] if status else None,
            "session_type": [t.value for t in session_type] if session_type else None,
            "search": search,
        },
        "data": data,
    }

@router.put("/reviews/{review_id}", response_model=AdminReviewResponse)
def update_review(
        review_id: int,
        data: UserReviewUpdate,
        db: Session = Depends(get_db),
        user = Depends(require_permissions(ASTROLOGER_VIEW))
):

    review = db.query(UserReview).filter(UserReview.id == review_id).first()

    if not review:
        raise HTTPException(404, detail="Review not found")

    if data.rating is not None:
        review.rating = data.rating

    if data.review is not None:
        review.review = data.review

    if data.reply is not None:
        review.reply = data.reply

    if data.isActive is not None:
        review.isActive = data.isActive

    if data.isDelete is not None:
        review.isDelete = data.isDelete

    if data.isPublic is not None:
        review.isPublic = data.isPublic

    # ✅ SET AUTOMATICALLY
    review.modifiedBy = user.id

    db.commit()
    db.refresh(review)

    return {
        "id": review.id,
        "user_id": review.userId,
        "user_name": review.user.name if review.user else None,
        "astrologer_id": review.astrologerId,
        "astrologer_name": review.astrologer.name if review.astrologer else None,
        "rating": review.rating,
        "review": review.review,
        "reply": review.reply,
        "is_active": review.isActive,
        "is_deleted": review.isDelete,
        "is_public": review.isPublic,
        "created_at": review.created_at,
        "updated_at": review.updated_at,
    }



# ✅ Soft delete review/rating
@router.delete("/reviews/{review_id}")
def soft_delete_review(review_id: int, db: Session = Depends(get_db),    user = Depends(require_permissions(ASTROLOGER_VIEW))
):
    review = db.query(UserReview).filter(UserReview.id == review_id).first()

    if not review:
        raise HTTPException(404, "Review not found")

    review.isDelete = True
    db.commit()

    return {"message": "Review deleted (soft delete)"}



# LIVE




# Pydantic schemas
class CouponCreateRequest(BaseModel):
    code: str
    max_usage: int = 500

class CouponUpdateRequest(BaseModel):
    max_usage: int = None
    is_active: bool = None

class CouponResponse(BaseModel):
    code: str
    max_usage: int
    used_count: int
    is_active: bool
    customers_used: List[str]

    class Config:
        orm_mode = True

# Create a new coupon
@router.post("/create", response_model=CouponResponse)
def create_coupon(
    payload: CouponCreateRequest,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(COUPON_MANAGE)),
):
    existing = db.query(Coupon).filter(Coupon.code == payload.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon code already exists")

    coupon = Coupon(
        code=payload.code,
        max_usage=payload.max_usage,
        used_count=0,
        is_active=True
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)

    return CouponResponse(
        code=coupon.code,
        max_usage=coupon.max_usage,
        used_count=coupon.used_count,
        is_active=coupon.is_active,
        customers_used=[]
    )
# Update coupon (activate/deactivate or change max usage)
@router.put("/coupon/update/{code}", response_model=CouponResponse)
def update_coupon(
    code: str,
    payload: CouponUpdateRequest,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(COUPON_MANAGE)),
):
    coupon = db.query(Coupon).filter(Coupon.code == code).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")

    if payload.max_usage is not None:
        coupon.max_usage = payload.max_usage
    if payload.is_active is not None:
        coupon.is_active = payload.is_active

    db.commit()
    db.refresh(coupon)

    # Get customers who used this coupon
    customers = (
        db.query(CustomerDetail)
        .filter(CustomerDetail.coupon_code == code)
        .all()
    )
    customer_names = [c.name for c in customers]

    return CouponResponse(
        code=coupon.code,
        max_usage=coupon.max_usage,
        used_count=coupon.used_count,
        is_active=coupon.is_active,
        customers_used=customer_names,
    )

# List all coupons
@router.get("/coupon/list", response_model=List[CouponResponse])
def list_coupons(db: Session = Depends(get_db),   user = Depends(require_permissions(COUPON_MANAGE))):
    coupons = db.query(Coupon).all()
    response = []
    for coupon in coupons:
        customers = db.query(CustomerDetail).filter(CustomerDetail.coupon_code == coupon.code).all()
        customer_names = [c.name for c in customers]
        response.append(
            CouponResponse(
                code=coupon.code,
                max_usage=coupon.max_usage,
                used_count=coupon.used_count,
                is_active=coupon.is_active,
                customers_used=customer_names
            )
        )
    return response

# Delete coupon
@router.delete("/coupon/delete/{code}")
def delete_coupon(
    code: str,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(COUPON_MANAGE))
):
    coupon = db.query(Coupon).filter(Coupon.code == code).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")

    db.delete(coupon)
    db.commit()

    return {
        "status": "success",
        "message": f"Coupon {code} deleted"
    }



TEXT_FIELDS = [...]  # your text field names
IMAGE_FIELDS = [...] # your image field names

@router.get("/admin_use/astrologers/unlock-status")
def admin_list_unlock_status(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),

    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),

    order_by: str = Query("astro_id"),
    order_dir: str = Query("asc", regex="^(asc|desc)$"),

    search: str | None = Query(None, description="Search by name, email, contact"),

    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
):
    # -------------------------------------------------
    # 0️⃣ Safe order_by
    # -------------------------------------------------
    allowed_order_fields = {
        "astro_id": AstrologerDetail.astro_id,
        "name": AstrologerDetail.name,
        "email": AstrologerDetail.email,
        "contactNo": AstrologerDetail.contactNo,
        "created_at": AstrologerDetail.created_at,
    }

    if order_by not in allowed_order_fields:
        raise HTTPException(400, f"Invalid order_by field: {order_by}")

    order_column = allowed_order_fields[order_by]
    order_func = asc if order_dir == "asc" else desc

    # -------------------------------------------------
    # 1️⃣ Base astrologer query
    # -------------------------------------------------
    astro_query = db.query(AstrologerDetail)

    if search:
        astro_query = astro_query.filter(
            or_(
                AstrologerDetail.name.ilike(f"%{search}%"),
                AstrologerDetail.email.ilike(f"%{search}%"),
                AstrologerDetail.contactNo.ilike(f"%{search}%"),
            )
        )

    if from_date:
        astro_query = astro_query.filter(
            AstrologerDetail.created_at >= datetime.combine(from_date, datetime.min.time())
        )

    if to_date:
        astro_query = astro_query.filter(
            AstrologerDetail.created_at <= datetime.combine(to_date, datetime.max.time())
        )

    total = astro_query.count()

    astrologers = (
        astro_query
        .order_by(order_func(order_column))
        .offset(offset)
        .limit(limit)
        .all()
    )

    if not astrologers:
        return {"success": True, "count": 0, "total": total, "data": []}

    astro_ids = [a.astro_id for a in astrologers]
    astro_map = {a.astro_id: a for a in astrologers}

    # -------------------------------------------------
    # 2️⃣ Pending changes
    # -------------------------------------------------
    pending_rows = (
        db.query(AstrologerPendingChanges)
        .filter(AstrologerPendingChanges.astrologer_id.in_(astro_ids))
        .all()
    )
    pending_map = {p.astrologer_id: p for p in pending_rows}

    # -------------------------------------------------
    # 3️⃣ Unlock requests — ONLY truly pending ones
    # -------------------------------------------------
    requests = (
        db.query(AstrologerUnlockRequest)
        .filter(
            AstrologerUnlockRequest.astrologer_id.in_(astro_ids),
            AstrologerUnlockRequest.status.in_(["pending", "partially_approved"])
        )
        # 🔥 ORDER BY created_at DESC so latest request wins
        .order_by(AstrologerUnlockRequest.created_at.desc())
        .all()
    )

    requests_by_astro = {}
    for r in requests:
        requests_by_astro.setdefault(r.astrologer_id, []).append(r)

    # -------------------------------------------------
    # 4️⃣ Build response
    # -------------------------------------------------
    result = []

    for astro_id in astro_ids:
        astro = astro_map[astro_id]
        pend = pending_map.get(astro_id)

        unlock_status = None
        if pend:
            unlock_status = {
                c.name: getattr(pend, c.name)
                for c in pend.__table__.columns
                if c.name not in ("id", "astrologer_id", "created_at", "updated_at")
            }

        pending_text_fields = {}
        pending_image_fields = {}

        # 🔥 Track which fields we've already collected
        #    so we don't show duplicates from multiple requests
        seen_fields = set()

        for req in requests_by_astro.get(astro_id, []):
            try:
                new_values = json.loads(req.new_values or "{}")
            except Exception:
                new_values = {}

            requested = normalize_fields(req.requested_fields)
            approved = normalize_fields(req.approved_fields)

            # 🔥 FIX 1: Only truly remaining (unapproved) fields
            remaining = requested - approved

            # 🔥 FIX 2: Skip if no remaining fields (fully approved but status not updated)
            if not remaining:
                continue

            for field in remaining:
                # 🔥 FIX 3: Skip if we already captured this field
                #    from a newer request (prevents duplicates)
                if field in seen_fields:
                    continue

                value = new_values.get(field)
                if value is None:
                    continue

                seen_fields.add(field)

                if field in TEXT_FIELDS:
                    pending_text_fields[field] = value
                elif field in IMAGE_FIELDS:
                    pending_image_fields[field] = value
                else:
                    pending_text_fields[field] = value

        # 🔥 FIX 4: Count only requests that actually have remaining fields
        active_requests = []
        for req in requests_by_astro.get(astro_id, []):
            requested = normalize_fields(req.requested_fields)
            approved = normalize_fields(req.approved_fields)
            remaining = requested - approved
            if remaining:
                active_requests.append(req)

        pending_count = len(active_requests)

        result.append({
            "astro_id": astro.astro_id,
            "name": astro.name,
            "email": astro.email,
            "contactNo": astro.contactNo,

            "unlock_status": unlock_status,
            "pending_text_fields": pending_text_fields,
            "pending_image_fields": pending_image_fields,

            "pending_request_count": pending_count,
            "has_pending_changes_row": pend is not None,
            "has_pending_requests": pending_count > 0
        })

    # -------------------------------------------------
    # 5️⃣ Pending FIRST
    # -------------------------------------------------
    result.sort(
        key=lambda x: (
            not x["has_pending_requests"],
            x["astro_id"]
        )
    )

    return {
        "success": True,
        "count": len(result),
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": result
    }


@router.put("/astro_update/unlock-fields/{astrologer_id}")
def admin_unlock_fields(
    astrologer_id: str,

    # ---------- BASIC ----------
    name: bool = Form(False),
    email: bool = Form(False),
    contactNo: bool = Form(False),
    countryCode: bool = Form(False),

    # ---------- PROFILE ----------
    primarySkill: bool = Form(False),
    astrologerCategoryId: bool = Form(False),
    languageKnown: bool = Form(False),
    experienceInYears: bool = Form(False),
    currentCity: bool = Form(False),
    highestQualification: bool = Form(False),
    learnAstrology: bool = Form(False),
    loginBio: bool = Form(False),

    # ---------- SOCIAL ----------
    instaProfileLink: bool = Form(False),
    facebookProfileLink: bool = Form(False),
    linkedInProfileLink: bool = Form(False),
    youtubeChannelLink: bool = Form(False),
    websiteProfileLink: bool = Form(False),

    # ---------- KYC ----------
    aadhaarNumber: bool = Form(False),
    panNumber: bool = Form(False),

    # ---------- BANK ----------
    bankName: bool = Form(False),
    accountNumber: bool = Form(False),
    ifscCode: bool = Form(False),
    upiId: bool = Form(False),

    # ---------- IMAGES ----------
    profileImage: bool = Form(False),
    aadhaarFrontImage: bool = Form(False),
    aadhaarBackImage: bool = Form(False),
    panCardImage: bool = Form(False),
    bankPassbookImage: bool = Form(False),
    cancelledChequeImage: bool = Form(False),
    bankStatementImage: bool = Form(False),

    # ---------- PAGINATION & SEARCH ----------
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, description="Search by field name, request status, or value"),

    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),
):
    import json
    from datetime import datetime
    from sqlalchemy import case, desc

    applied_fields = set()
    skipped_fields = {}

    # ------------------------------------------------
    # Helpers
    # ------------------------------------------------
    def is_true(v):
        return str(v).lower() == "true"

    def normalize_fields(value):
        if not value:
            return set()
        if isinstance(value, list):
            return set(value)
        if isinstance(value, str):
            value = value.strip()
            if value.startswith("["):
                try:
                    return set(json.loads(value))
                except Exception:
                    return set()
            return set(v.strip() for v in value.split(",") if v.strip())
        return set()

    # ✅ UNIQUE FIELD CHECKER
    UNIQUE_FIELDS = {
        "contactNo": AstrologerDetail.contactNo,
        "email": AstrologerDetail.email,
        "aadhaarNumber": AstrologerDetail.aadhaarNumber,
        "panNumber": AstrologerDetail.panNumber,
        "accountNumber": AstrologerDetail.accountNumber,
        "upiId": AstrologerDetail.upiId,
    }

    def check_duplicate(field_name, new_value, current_astro_id):
        if field_name not in UNIQUE_FIELDS:
            return None
        if not new_value:
            return None

        column = UNIQUE_FIELDS[field_name]
        existing = (
            db.query(AstrologerDetail)
            .filter(
                column == new_value,
                AstrologerDetail.astro_id != current_astro_id,
                AstrologerDetail.isDelete == False,
            )
            .first()
        )

        if existing:
            return (
                f"'{field_name}' value '{new_value}' already belongs to "
                f"astrologer '{existing.name}' ({existing.astro_id})"
            )
        return None

    # ------------------------------------------------
    # 1️⃣ Admin-selected fields
    # ------------------------------------------------
    admin_selected_raw = {
        "name": name,
        "email": email,
        "contactNo": contactNo,
        "countryCode": countryCode,
        "primarySkill": primarySkill,
        "astrologerCategoryId": astrologerCategoryId,
        "languageKnown": languageKnown,
        "experienceInYears": experienceInYears,
        "currentCity": currentCity,
        "highestQualification": highestQualification,
        "learnAstrology": learnAstrology,
        "loginBio": loginBio,
        "instaProfileLink": instaProfileLink,
        "facebookProfileLink": facebookProfileLink,
        "linkedInProfileLink": linkedInProfileLink,
        "youtubeChannelLink": youtubeChannelLink,
        "websiteProfileLink": websiteProfileLink,
        "aadhaarNumber": aadhaarNumber,
        "panNumber": panNumber,
        "bankName": bankName,
        "accountNumber": accountNumber,
        "ifscCode": ifscCode,
        "upiId": upiId,
        "profileImage": profileImage,
        "aadhaarFrontImage": aadhaarFrontImage,
        "aadhaarBackImage": aadhaarBackImage,
        "panCardImage": panCardImage,
        "bankPassbookImage": bankPassbookImage,
        "cancelledChequeImage": cancelledChequeImage,
        "bankStatementImage": bankStatementImage,
    }

    admin_selected_fields = {
        field for field, value in admin_selected_raw.items() if is_true(value)
    }

    if not admin_selected_fields:
        raise HTTPException(400, "No fields selected to approve")

    # ------------------------------------------------
    # 2️⃣ Load astrologer
    # ------------------------------------------------
    astro = db.query(AstrologerDetail).filter_by(
        astro_id=astrologer_id,
        isDelete=False,
    ).first()

    if not astro:
        raise HTTPException(404, "Astrologer not found")

    # ------------------------------------------------
    # 3️⃣ Load unlock requests with SEARCH
    # ------------------------------------------------
    status_priority = case(
        (AstrologerUnlockRequest.status == "pending", 1),
        (AstrologerUnlockRequest.status == "partially_approved", 2),
        else_=3,
    )

    base_query = (
        db.query(AstrologerUnlockRequest)
        .filter(
            AstrologerUnlockRequest.astrologer_id == astrologer_id,
            AstrologerUnlockRequest.status.in_(["pending", "partially_approved"]),
        )
    )

    # ✅ SEARCH FILTER
    if search:
        search_term = search.strip()
        base_query = base_query.filter(
            or_(
                # Search by request ID
                AstrologerUnlockRequest.id.ilike(f"%{search_term}%")
                if isinstance(AstrologerUnlockRequest.id.type, String)
                else AstrologerUnlockRequest.id == (
                    int(search_term) if search_term.isdigit() else -1
                ),

                # Search by status
                AstrologerUnlockRequest.status.ilike(f"%{search_term}%"),

                # Search by requested field names
                AstrologerUnlockRequest.requested_fields.ilike(f"%{search_term}%"),

                # Search by new values
                AstrologerUnlockRequest.new_values.ilike(f"%{search_term}%"),

                # Search by approved fields
                AstrologerUnlockRequest.approved_fields.ilike(f"%{search_term}%"),
            )
        )

    base_query = base_query.order_by(
        status_priority,
        desc(AstrologerUnlockRequest.created_at),
    )

    total_requests = base_query.count()

    if total_requests == 0:
        raise HTTPException(
            400,
            {
                "message": "No pending unlock requests found",
                "search": search,
                "astrologer_id": astrologer_id,
            },
        )

    requests = base_query.offset((page - 1) * size).limit(size).all()

    # ------------------------------------------------
    # 4️⃣ Apply approvals with duplicate check
    # ------------------------------------------------
    remaining_to_approve = set(admin_selected_fields)

    for req in requests:
        requested = normalize_fields(req.requested_fields)
        approved = normalize_fields(req.approved_fields)

        try:
            new_values = json.loads(req.new_values or "{}")
        except Exception:
            new_values = {}

        pending_in_this_request = requested - approved
        fields_to_approve = remaining_to_approve & pending_in_this_request

        for field in fields_to_approve:
            if field not in new_values or not hasattr(astro, field):
                skipped_fields[field] = "Field not found in new_values or model"
                continue

            new_value = new_values[field]

            # Skip empty values
            if new_value is None or (isinstance(new_value, str) and not new_value.strip()):
                skipped_fields[field] = "Empty value"
                continue

            # Check for duplicates
            duplicate_error = check_duplicate(field, new_value, astrologer_id)
            if duplicate_error:
                skipped_fields[field] = duplicate_error
                continue

            # Apply value
            setattr(astro, field, new_value)
            approved.add(field)
            applied_fields.add(field)
            remaining_to_approve.discard(field)

        req.approved_fields = json.dumps(sorted(approved))

        still_pending = requested - approved
        req.status = "approved" if not still_pending else "partially_approved"
        req.updated_at = datetime.utcnow()

    # ------------------------------------------------
    # 5️⃣ Check results
    # ------------------------------------------------
    if not applied_fields and skipped_fields:
        raise HTTPException(
            409,
            {
                "message": "No fields could be approved due to validation errors",
                "skipped_fields": skipped_fields,
            },
        )

    if not applied_fields:
        raise HTTPException(400, "No matching fields found to approve")

    # ------------------------------------------------
    # 6️⃣ Freeze logic
    # ------------------------------------------------
    still_pending_count = (
        db.query(AstrologerUnlockRequest)
        .filter(
            AstrologerUnlockRequest.astrologer_id == astrologer_id,
            AstrologerUnlockRequest.status.in_(["pending", "partially_approved"]),
        )
        .count()
    )

    astro.isFrozen = still_pending_count > 0
    astro.updated_at = datetime.utcnow()

    # ------------------------------------------------
    # 7️⃣ Commit
    # ------------------------------------------------
    db.commit()
    db.refresh(astro)

    return {
        "success": True,
        "astrologer_id": astrologer_id,
        "astrologer_name": astro.name,

        "approved_fields": sorted(applied_fields),
        "approved_count": len(applied_fields),

        "skipped_fields": skipped_fields if skipped_fields else None,
        "skipped_count": len(skipped_fields),

        "still_pending_requests": still_pending_count,
        "is_frozen": astro.isFrozen,

        "search": search,

        "pagination": {
            "page": page,
            "size": size,
            "total": total_requests,
            "pages": (total_requests + size - 1) // size,
        },

        "message": f"Approved {len(applied_fields)} field(s), Skipped {len(skipped_fields)} field(s)",
    }



@router.post("/add_cosmic_service", response_model=CosmicServiceOut)
def add_service(
    payload: CosmicServiceCreate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(COSMIC_MANAGE)),
):
    final_price = payload.price + (payload.price * payload.gst_percent / 100)

    service = CosmicService(
        name=payload.name,
        price=payload.price,
        gst_percent=payload.gst_percent,
        final_price=final_price,
        icon=payload.icon,
    )

    db.add(service)
    db.commit()
    db.refresh(service)

    # ✅ FIX
    return CosmicServiceOut.model_validate(service)



@router.patch("/cosmic_service/{service_id}", response_model=CosmicServiceOut)
def update_service(
    service_id: int,
    payload: CosmicServiceUpdate,
    db: Session = Depends(get_db),
    user = Depends(require_permissions(COSMIC_MANAGE))
):
    service = db.query(CosmicService).filter(
        CosmicService.id == service_id,
        CosmicService.is_deleted == False
    ).first()

    if not service:
        raise HTTPException(404, "Service not found")

    for key, value in payload.dict(exclude_unset=True).items():
        setattr(service, key, value)

    # Recalculate final price
    service.final_price = service.price + (service.price * service.gst_percent / 100)

    db.commit()
    db.refresh(service)
    return service

@router.delete("/delete/cosmic/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(COSMIC_MANAGE)),
):
    service = db.query(CosmicService).filter(CosmicService.id == service_id).first()
    if not service:
        raise HTTPException(404, "Service not found")

    service.is_deleted = True
    db.commit()
    return {"message": "Service deleted"}

@router.get("/get_all_cosmic", response_model=dict)
def list_all_services(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(COSMIC_MANAGE)),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    offset = (page - 1) * size

    query = db.query(CosmicService).filter(
        CosmicService.is_deleted == False
    )

    total = query.count()

    services = (
        query
        .order_by(CosmicService.id.asc())
        .offset(offset)
        .limit(size)
        .all()
    )

    return {
        "page": page,
        "size": size,
        "total": total,
        "services": [
            CosmicServiceOut.model_validate(s)
            for s in services
        ]
    }


@router.get("/get_active_service", response_model=dict)
def get_active_services(
    db: Session = Depends(get_db),

    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user=Depends(require_permissions(COSMIC_MANAGE)),

):
    offset = (page - 1) * size

    query = (
        db.query(CosmicService)
        .filter(
            CosmicService.is_active == True,
            CosmicService.is_deleted == False
        )
    )

    total = query.count()

    services = (
        query
        .order_by(CosmicService.id.asc())
        .offset(offset)
        .limit(size)
        .all()
    )

    return {
        "status": True,
        "page": page,
        "size": size,
        "total": total,
        "services": [CosmicServiceOut.model_validate(s) for s in services]
    }



@router.post("/create_credentials", response_model=AdminCredentialResponse)
def create_credentials(
    data: AdminCredentialCreate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ADMIN_ALL)),
):
    obj = AdminCredential(**data.dict())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/list_credentials", response_model=List[AdminCredentialResponse])
def list_credentials(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ADMIN_ALL)),
):
    return db.query(AdminCredential).all()


@router.get("/get_credential/{credential_id}", response_model=AdminCredentialResponse)
def get_credential(
    credential_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ADMIN_ALL)),
):
    obj = db.query(AdminCredential).filter(AdminCredential.id == credential_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Credential not found")
    return obj


@router.put("/update_credential/{credential_id}", response_model=AdminCredentialResponse)
def update_credential(
    credential_id: str,
    data: AdminCredentialUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ADMIN_ALL)),
):
    obj = db.query(AdminCredential).filter(AdminCredential.id == credential_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Credential not found")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(obj, key, value)

    db.commit()
    db.refresh(obj)
    return obj

# AGORA CONFIG
@router.post("/agora_config", response_model=AgoraConfigResponse)
def create_agora_config(
    data: AgoraConfigCreate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(AGORA_CONFIG_CREATE)),
):
    existing = db.query(AgoraConfig).filter(
        AgoraConfig.app_id == data.app_id
    ).first()
    if existing:
        raise HTTPException(400, "App ID already exists")

    config = AgoraConfig(**data.dict())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config



# ✅ List all configs
@router.get("/agora_config", response_model=List[AgoraConfigResponse])
def list_agora_configs(
    db: Session = Depends(get_db),
    user=Depends(require_permissions(AGORA_CONFIG_VIEW)),
):
    return db.query(AgoraConfig).all()





# ✅ Get single config
@router.get("/agora_config/{config_id}", response_model=AgoraConfigResponse)
def get_agora_config(
    config_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(AGORA_CONFIG_VIEW)),
):
    config = db.query(AgoraConfig).filter(
        AgoraConfig.id == config_id
    ).first()

    if not config:
        raise HTTPException(404, "Agora config not found")

    return config




# ✅ Update config
@router.put("/agora_config/{config_id}", response_model=AgoraConfigResponse)
def update_agora_config(
    config_id: int,
    data: AgoraConfigUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(AGORA_CONFIG_UPDATE)),
):
    config = db.query(AgoraConfig).filter(
        AgoraConfig.id == config_id
    ).first()

    if not config:
        raise HTTPException(404, "Agora config not found")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(config, key, value)

    db.commit()
    db.refresh(config)
    return config




# ✅ Delete config
@router.delete("/agora_config/{config_id}")
def delete_agora_config(
    config_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(AGORA_CONFIG_DELETE)),
):
    config = db.query(AgoraConfig).filter(
        AgoraConfig.id == config_id
    ).first()

    if not config:
        raise HTTPException(404, "Agora config not found")

    db.delete(config)
    db.commit()
    return {"success": True, "message": "Agora config deleted"}




@router.post("/wallet/refund", response_model=dict)
def refund_to_customer(
    request: RefundRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions(WALLET_VIEW)),
):
    """
    Refund Flow:
    1. Find original transaction
    2. Validate eligibility
    3. Map astrologer user_id → astro_id
    4. Lock & fetch wallets
    5. Credit customer wallet
    6. Debit astrologer wallet
    7. Create refund ledger entries
    8. Mark original transaction refunded
    """

    # =========================================
    # STEP 1: Fetch Original Transaction
    # =========================================
    original_txn = (
        db.query(WalletTransaction)
        .filter(WalletTransaction.id == request.transaction_id)
        .with_for_update()
        .first()
    )

    if not original_txn:
        raise HTTPException(404, "Original transaction not found")

    if original_txn.status == "refunded":
        raise HTTPException(400, "Transaction already refunded")

    allowed_types = ["chat", "audio_call", "video_call", "send_money"]
    if original_txn.transaction_type not in allowed_types:
        raise HTTPException(
            400,
            f"Refund not allowed for transaction type: {original_txn.transaction_type}"
        )

    # =========================================
    # STEP 2: Refund Amount
    # =========================================
    refund_amount = request.refund_amount or original_txn.amount

    if refund_amount <= 0:
        raise HTTPException(400, "Refund amount must be greater than 0")

    if refund_amount > original_txn.amount:
        raise HTTPException(
            400,
            f"Refund amount ₹{refund_amount} exceeds original ₹{original_txn.amount}"
        )

    customer_user_id = original_txn.from_user_id      # users.id
    astrologer_user_id = original_txn.to_user_id      # users.id

    if not customer_user_id or not astrologer_user_id:
        raise HTTPException(400, "Invalid transaction users")

    # =========================================
    # STEP 3: Map astrologer user_id → astro_id
    # =========================================
    astro_id = (
        db.query(AstrologerDetail.astro_id)
        .filter(AstrologerDetail.user_id == astrologer_user_id)
        .scalar()
    )

    if not astro_id:
        raise HTTPException(
            404,
            f"Astrologer profile not found for user: {astrologer_user_id}"
        )

    # =========================================
    # STEP 4: Lock Wallets
    # =========================================

    # Customer wallet
    customer_wallet = (
        db.query(UserWallet)
        .filter(
            UserWallet.user_id == customer_user_id,
            UserWallet.is_active == True,
            UserWallet.is_delete == False
        )
        .with_for_update()
        .first()
    )

    if not customer_wallet:
        raise HTTPException(
            404,
            f"Customer wallet not found for user: {customer_user_id}"
        )

    # Astrologer wallet
    astrologer_wallet = (
        db.query(AstrologerWallet)
        .filter(
            AstrologerWallet.astrologer_id == astro_id,
            AstrologerWallet.isActive == True,
            AstrologerWallet.isDelete == False
        )
        .with_for_update()
        .first()
    )

    if not astrologer_wallet:
        raise HTTPException(
            404,
            f"Astrologer wallet not found for astro_id: {astro_id}"
        )

    if astrologer_wallet.amount < refund_amount:
        raise HTTPException(
            400,
            "Astrologer has insufficient balance for refund"
        )

    # =========================================
    # STEP 5: Process Refund
    # =========================================
    try:
        # Credit customer
        customer_wallet.amount += refund_amount
        customer_wallet.updated_at = datetime.utcnow()

        # Debit astrologer
        astrologer_wallet.amount -= refund_amount
        astrologer_wallet.updated_at = datetime.utcnow()

        # Customer refund ledger (CREDIT)
        customer_refund_txn = WalletTransaction(
            amount=refund_amount,
            astrologer_amount=0,
            transaction_type="refund",
            is_credit=True,
            status="success",
            from_user_id=astrologer_user_id,
            to_user_id=customer_user_id,
            reason=request.reason or "Admin initiated refund",  # ✅ ADD THIS
        )
        db.add(customer_refund_txn)

        astrologer_refund_txn = WalletTransaction(
            amount=refund_amount,
            astrologer_amount=refund_amount,
            transaction_type="refund",
            is_credit=False,
            status="success",
            from_user_id=astrologer_user_id,
            to_user_id=customer_user_id,
            reason=request.reason or "Admin initiated refund",  # ✅ ADD THIS
        )
        db.add(astrologer_refund_txn)

        # Mark original transaction refunded
        original_txn.status = "refunded"

        db.commit()

        db.refresh(customer_refund_txn)
        db.refresh(astrologer_refund_txn)
        db.refresh(customer_wallet)
        db.refresh(astrologer_wallet)

    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Refund failed: {str(e)}")

    # =========================================
    # STEP 6: Response
    # =========================================
    customer_name = (
        db.query(User.name)
        .filter(User.id == customer_user_id)
        .scalar()
    ) or "Unknown"

    astrologer_name = (
        db.query(AstrologerDetail.name)
        .filter(AstrologerDetail.astro_id == astro_id)
        .scalar()
    ) or "Unknown"

    return {
        "success": True,
        "message": f"Refund of ₹{refund_amount} processed successfully",
        "data": {
            "original_transaction_id": original_txn.id,
            "refund_amount": refund_amount,
            "customer": {
                "id": customer_user_id,
                "name": customer_name,
                "new_balance": float(customer_wallet.amount),
                "refund_transaction_id": customer_refund_txn.id,
            },
            "astrologer": {
                "user_id": astrologer_user_id,
                "astro_id": astro_id,
                "name": astrologer_name,
                "new_balance": float(astrologer_wallet.amount),
                "refund_transaction_id": astrologer_refund_txn.id,
            },
            "reason": request.reason or "Admin initiated refund",
            "refunded_at": datetime.utcnow().isoformat(),
        }
    }


@router.get("/wallet/refunds", response_model=dict)
def get_refunds(
    customer_name: Optional[str] = Query(None),
    astrologer_name: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    astrologer_user_id: Optional[str] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    admin=Depends(require_permissions(WALLET_VIEW)),
):
    """
    Admin – Get refunds with name search & date filters
    """

    query = (
        db.query(WalletTransaction)
        .filter(WalletTransaction.transaction_type == "refund")
    )

    # ---------------------------
    # ID filters
    # ---------------------------
    if user_id:
        query = query.filter(WalletTransaction.to_user_id == user_id)

    if astrologer_user_id:
        query = query.filter(WalletTransaction.from_user_id == astrologer_user_id)

    # ---------------------------
    # Date filters
    # ---------------------------
    if from_date:
        query = query.filter(
            WalletTransaction.created_at >= datetime.combine(from_date, datetime.min.time())
        )

    if to_date:
        query = query.filter(
            WalletTransaction.created_at <= datetime.combine(to_date, datetime.max.time())
        )

    # ---------------------------
    # Name search filters
    # ---------------------------
    if customer_name:
        query = query.join(
            User,
            User.id == WalletTransaction.to_user_id
        ).filter(
            User.name.ilike(f"%{customer_name}%")
        )

    if astrologer_name:
        query = query.join(
            AstrologerDetail,
            AstrologerDetail.user_id == WalletTransaction.from_user_id
        ).filter(
            AstrologerDetail.name.ilike(f"%{astrologer_name}%")
        )

    total = query.distinct().count()

    refunds = (
        query
        .order_by(WalletTransaction.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    results = []

    for txn in refunds:
        customer_name_db = (
            db.query(User.name)
            .filter(User.id == txn.to_user_id)
            .scalar()
        ) or "Unknown"

        astrologer_name_db = (
            db.query(AstrologerDetail.name)
            .filter(AstrologerDetail.user_id == txn.from_user_id)
            .scalar()
        ) or "Unknown"

        results.append({
            "refund_transaction_id": txn.id,
            "refund_amount": txn.amount,
            "refund_type": "credit" if txn.is_credit else "debit",
            "status": txn.status,
            "reason": txn.reason ,  # ✅ ADD THIS
            "refund_date": txn.created_at,
            "customer": {
                "user_id": txn.to_user_id,
                "name": customer_name_db
            },
            "astrologer": {
                "user_id": txn.from_user_id,
                "name": astrologer_name_db
            }
        })
    return {
        "success": True,
        "total": total,
        "count": len(results),
        "refunds": results
    }

@router.get("/customer-wallet-passbook")
def customer_wallet_passbook(
    search: str = Query(None),
    from_date: date = Query(None),
    to_date: date = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
current_user=Depends(require_permissions(WITHDRAWAL_MANAGE)),
):

    query = db.query(WalletTransaction, User).join(
        User,
        WalletTransaction.from_user_id == User.id
    ).filter(
        WalletTransaction.from_user_id.like("user_%")
    )

    # Search by customer name
    if search:
        query = query.filter(User.name.ilike(f"%{search}%"))

    # Filter by date range
    if from_date:
        query = query.filter(func.date(WalletTransaction.created_at) >= from_date)

    if to_date:
        query = query.filter(func.date(WalletTransaction.created_at) <= to_date)

    total = query.count()

    transactions = query.order_by(
        WalletTransaction.created_at.desc()
    ).offset((page - 1) * size).limit(size).all()

    data = []

    for t, user in transactions:

        credit_amount = 0
        debit_amount = 0

        # Refund should always credit customer
        if t.status == "refunded":
            credit_amount = t.amount

        else:
            credit_amount = t.amount if t.is_credit else 0
            debit_amount = t.amount if not t.is_credit else 0

        data.append({
            "user_id": t.from_user_id,
            "customer_name": user.name,
            "date": t.created_at,
            "credit": credit_amount,
            "debit": debit_amount,
            "status": t.status
        })

    return {
        "total_records": total,
        "page": page,
        "size": size,
        "transactions": data
    }


@router.get("/astrologer-wallet-passbook")
def astrologer_wallet_passbook(
    search: str = Query(None),
    from_date: date = Query(None),
    to_date: date = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(require_permissions(WITHDRAWAL_MANAGE)),
):

    query = db.query(
        WalletTransaction,
        AstrologerDetail,
        User
    ).join(
        User, WalletTransaction.from_user_id == User.id
    ).join(
        AstrologerDetail, WalletTransaction.to_user_id == AstrologerDetail.user_id
    )

    # Search
    if search:
        query = query.filter(
            or_(
                AstrologerDetail.name.ilike(f"%{search}%"),
                User.name.ilike(f"%{search}%"),
                User.id.ilike(f"%{search}%")
            )
        )

    # Date filters
    if from_date:
        query = query.filter(func.date(WalletTransaction.created_at) >= from_date)

    if to_date:
        query = query.filter(func.date(WalletTransaction.created_at) <= to_date)

    total = query.count()

    transactions = query.order_by(
        WalletTransaction.created_at.desc()
    ).offset((page - 1) * size).limit(size).all()

    data = []

    for t, astro, user in transactions:

        # Fix for credit amount
        credit_amount = 0
        debit_amount = 0

        if t.status == "refunded":
            debit_amount = t.astrologer_amount if t.astrologer_amount else t.amount
        else:
            credit_amount = t.astrologer_amount if t.astrologer_amount else t.amount

        data.append({
            "astrologer_name": astro.name,
            "date": t.created_at,
            "credit": credit_amount,
            "debit": debit_amount,
            "status": t.status
        })

    return {
        "total_records": total,
        "page": page,
        "size": size,
        "transactions": data
    }


@router.put("/app-version")
def update_app_version(
    data: AppVersionUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),
):
    version = db.query(AppVersion).filter(
        AppVersion.user_type == data.user_type
    ).first()

    if not version:
        version = AppVersion(**data.dict())
        db.add(version)
    else:
        version.android_min_build = data.android_min_build
        version.ios_min_build = data.ios_min_build
        version.force_update = data.force_update
        version.update_message = data.update_message
        version.play_store_url = data.play_store_url
        version.app_store_url = data.app_store_url

    db.commit()
    db.refresh(version)

    return {"message": f"{data.user_type} app version updated successfully"}


@router.get("/app-version")
def get_app_version(
    user_type: str,   # 👈 ADD THIS
    db: Session = Depends(get_db),
    user=Depends(require_permissions(ASTROLOGER_VIEW)),
):
    version = db.query(AppVersion).filter(
        AppVersion.user_type == user_type
    ).first()

    if not version:
        raise HTTPException(
            status_code=404,
            detail=f"{user_type} app version not set"
        )

    return {
        "user_type": version.user_type,  # optional but good
        "android_min_build": version.android_min_build,
        "ios_min_build": version.ios_min_build,
        "force_update": version.force_update,
        "update_message": version.update_message,
        "play_store_url": version.play_store_url,
        "app_store_url": version.app_store_url,
    }