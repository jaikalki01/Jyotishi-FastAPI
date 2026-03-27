# app/crud/admin_customer.py
from typing import Tuple, List, Dict, Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc, or_
from datetime import datetime, date, timedelta

from app.models.models import CustomerDetail, User

from app.utils.authenticate import india_tz


def _apply_filters(q, filters: Dict[str, Any]):
    name = filters.get("name")
    if name:
        q = q.filter(CustomerDetail.name.ilike(f"%{name}%"))

    contact = filters.get("contactNo")
    if contact:
        q = q.filter(CustomerDetail.contactNo.ilike(f"%{contact}%"))

    date_from = filters.get("date_from")
    date_to = filters.get("date_to")
    if date_from and isinstance(date_from, date) and date_to and isinstance(date_to, date):
        # include full day for date_to
        dt_from = datetime.combine(date_from, datetime.min.time())
        dt_to = datetime.combine(date_to, datetime.max.time())
        q = q.filter(CustomerDetail.created_at.between(dt_from, dt_to))
    elif date_from:
        dt_from = datetime.combine(date_from, datetime.min.time()) if isinstance(date_from, date) else date_from
        q = q.filter(CustomerDetail.created_at >= dt_from)
    elif date_to:
        dt_to = datetime.combine(date_to, datetime.max.time()) if isinstance(date_to, date) else date_to
        q = q.filter(CustomerDetail.created_at <= dt_to)

    # exclude soft deleted by default
    q = q.filter(CustomerDetail.isDelete == False)
    return q

def list_customers(db: Session, filters: dict, page: int, size: int, sort_by: str, sort_order: str):
    query = db.query(CustomerDetail).filter(CustomerDetail.isDelete == False)

    # ========== FILTERS ========= #
    if filters.get("name"):
        query = query.filter(CustomerDetail.name.ilike(f"%{filters['name']}%"))

    if filters.get("contactNo"):
        query = query.filter(CustomerDetail.contactNo.ilike(f"%{filters['contactNo']}%"))

    if filters.get("date_from"):
        query = query.filter(CustomerDetail.created_at >= filters["date_from"])

    if filters.get("date_to"):
        # include full day filter (until 23:59:59)
        date_to = datetime.combine(filters["date_to"], datetime.max.time())
        query = query.filter(CustomerDetail.created_at <= date_to)

    # ========== SORTING ========= #
    if hasattr(CustomerDetail, sort_by):
        sort_column = getattr(CustomerDetail, sort_by)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

    # ========== PAGINATION ========= #
    total = query.count()
    data = query.offset((page - 1) * size).limit(size).all()

    return data, total
def get_customer(db: Session, customer_id: str) -> Optional[CustomerDetail]:
    return db.query(CustomerDetail).filter(CustomerDetail.id == customer_id, CustomerDetail.is_delete == False).first()

def create_customer(db: Session, data: Dict[str, Any]) -> CustomerDetail:
    obj = CustomerDetail(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def update_customer(db: Session, customer: CustomerDetail, updates: Dict[str, Any]) -> CustomerDetail:
    for k, v in updates.items():
        # Only set attributes that exist on the model
        if hasattr(customer, k):
            setattr(customer, k, v)
    customer.updated_at = datetime.utcnow()
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def soft_delete_customer(db: Session, user_id: str) -> None:
    user = db.query(User).filter(
        User.id == user_id,
        User.role == "customer"
    ).first()

    if not user:
        raise ValueError("User not found")

    if user.is_deleted:
        raise ValueError("Already deleted")

    user.is_deleted = True
    user.is_active = False

    db.commit()
def restore_customer(db: Session, user_id: str) -> bool:
    user = db.query(User).filter(
        User.id == user_id,
        User.role == "customer"
    ).first()

    if not user:
        return False

    if not user.is_deleted:
        return False

    user.is_deleted = False
    user.is_active = True

    db.commit()
    return True
def set_customer_status(db: Session, user_id: str, status: int):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 👉 DELETE
    if status == 1:
        user.is_deleted = True
        user.is_active = False

    # 👉 REACTIVATE
    else:
        user.is_deleted = False
        user.is_active = True

    db.commit()

    print("USER:", user.is_deleted)