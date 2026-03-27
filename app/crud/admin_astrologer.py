# app/crud/admin_astrologer.py
from typing import Tuple, List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc, or_, and_
from app.models import models
from app.models.models import AstrologerDetail, User  # adjust import path if needed

def _apply_astrologer_filters(q, filters: Dict[str, Any]):
    # name: search in astrologer.name OR user.name
    name = filters.get("name")
    if name:
        q = q.filter(
            or_(
                AstrologerDetail.name.ilike(f"%{name}%"),
                User.name.ilike(f"%{name}%")
            )
        )
    # email: only in User table (joined)
    email = filters.get("email")
    if email:
        q = q.filter(User.email.ilike(f"%{email}%"))
    # phone: search in astrologer.contactNo OR user.contactNo
    phone = filters.get("phone")
    if phone:
        q = q.filter(
            or_(
                AstrologerDetail.contactNo.ilike(f"%{phone}%"),
                User.contactNo.ilike(f"%{phone}%")
            )
        )
    # date range on astrologer.created_at
    date_from = filters.get("date_from")
    date_to = filters.get("date_to")
    if date_from and date_to:
        q = q.filter(AstrologerDetail.created_at.between(date_from, date_to))
    elif date_from:
        q = q.filter(AstrologerDetail.created_at >= date_from)
    elif date_to:
        q = q.filter(AstrologerDetail.created_at <= date_to)
    # exclude soft deleted by default
    q = q.filter(AstrologerDetail.isDelete == False)
    return q

def list_astrologers(db, filters, page, size, sort_by, sort_order):
    query = db.query(AstrologerDetail)

    if filters.get("astro_id"):
        query = query.filter(AstrologerDetail.astro_id == filters["astro_id"])

    if filters.get("name"):
        query = query.filter(AstrologerDetail.name.like(f"%{filters['name']}%"))

    if filters.get("email"):
        query = query.filter(AstrologerDetail.email.like(f"%{filters['email']}%"))

    if filters.get("phone"):
        query = query.filter(AstrologerDetail.contactNo.like(f"%{filters['phone']}%"))

    if filters.get("date_from"):
        query = query.filter(AstrologerDetail.created_at >= filters["date_from"])

    if filters.get("date_to"):
        query = query.filter(AstrologerDetail.created_at <= filters["date_to"])

    order = asc if sort_order == "asc" else desc
    query = query.order_by(order(getattr(AstrologerDetail, sort_by)))

    total = query.count()
    items = query.offset((page - 1) * size).limit(size).all()

    return items, total


def get_astrologer(db: Session, astro_id: str) -> Optional[AstrologerDetail]:
    return db.query(AstrologerDetail).filter(AstrologerDetail.astro_id == astro_id, AstrologerDetail.isDelete == False).first()

def update_astrologer(db: Session, astro_id: str, updates: Dict[str, Any]) -> Optional[AstrologerDetail]:
    obj = db.query(AstrologerDetail).filter(AstrologerDetail.astro_id == astro_id).first()
    if not obj:
        return None
    for k, v in updates.items():
        # skip None values (partial update)
        if v is None:
            continue
        if hasattr(obj, k):
            setattr(obj, k, v)
    obj.updated_at = datetime.utcnow()
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def soft_delete_astrologer(db: Session, astro_id: str) -> bool:
    astro = db.query(AstrologerDetail).filter(
        AstrologerDetail.astro_id == astro_id,
        AstrologerDetail.isDelete == False
    ).first()

    if not astro:
        return False

    astro.isDelete = True
    astro.isActive = False   # 🔐 recommended
    astro.deleted_at = datetime.utcnow()

    db.commit()
    return True

def restore_astrologer(db: Session, astro_id: str) -> bool:
    astro = db.query(AstrologerDetail).filter(
        AstrologerDetail.astro_id == astro_id,
        AstrologerDetail.isDelete == True
    ).first()

    if not astro:
        return False

    astro.isDelete = False
    astro.isActive = True
    astro.deleted_at = None
    astro.updated_at = datetime.utcnow()

    db.commit()
    return True


def create_chat_transaction(
    db: Session,
    current_user: User,
    astrologer_id: str,
    amount: float,
):
    # 1️⃣ Get astrologer profile
    astrologer = db.query(AstrologerDetail).filter(
        AstrologerDetail.astro_id == astrologer_id,
        AstrologerDetail.isDelete == False
    ).first()

    if not astrologer:
        raise HTTPException(status_code=404, detail="Astrologer not found")

    # 2️⃣ Create debit transaction (user → astrologer)
    tx = WalletTransaction(
        amount=amount,
        transaction_type="chat",
        is_credit=False,
        status="success",

        from_user_id=current_user.id,     # always users.id
        to_user_id=astrologer.user_id,    # ✅ FIXED HERE

    )

    db.add(tx)
    db.commit()
    db.refresh(tx)

    return tx
