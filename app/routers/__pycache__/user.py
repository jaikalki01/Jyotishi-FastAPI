from typing import List
from datetime import timedelta, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.schemas import order as order_schema
from app.crud import user as crud_user

from app import schemas, crud, models
from app.authentication import (
    get_current_admin_user,
    get_current_user,
    create_access_token,
    get_user_by_email,
    SECRET_KEY,
    ALGORITHM,
)
from app.database import get_db
from app.mail import send_reset_email
from app.models import Order, User
from app.models.order import OrderTracking
from app.security import get_password_hash, verify_password
from app.schemas.user import (
    UserOut,
    Token,
    ChangePasswordRequest,
    SuccessMessage,
    ResetPasswordRequest,
    ForgotPasswordRequest,
    UserSettingsUpdate,
    UserSettingsOut,
    UserCreate,
)
from app.schemas.wishlist import WishlistCreate, WishlistItemOut
from app.schemas.cart import CartItemCreate, CartItemOut, CartItemUpdate
from app.crud import cart as cart_crud

router = APIRouter(prefix="/api/v1/users", tags=["Users"])

# ============================================================
# 🧍 USER AUTHENTICATION & ACCOUNT
# ============================================================

@router.post("/signUp", response_model=SuccessMessage)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    db_user = crud_user.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        password=hashed_password,
        phone=user.phone,
        address_line1=user.address_line1,
        address_line2=user.address_line2,
        city=user.city,
        region=user.region,
        postal_code=user.postal_code,
        country=user.country,
        created_at=datetime.utcnow(),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {"message": "Registration successful"}


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = get_user_by_email(db, form_data.username)
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}






# ============================================================
# 🔐 PASSWORD MANAGEMENT
# ============================================================

@router.post("/change-password", response_model=SuccessMessage)
def change_password(
    data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Change user password"""
    if not verify_password(data.old_password, current_user.password):
        raise HTTPException(status_code=400, detail="Incorrect old password")

    current_user.password = get_password_hash(data.new_password)
    db.commit()
    return {"message": "Password changed successfully"}


@router.post("/forgot-password", response_model=SuccessMessage)
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Send reset password email"""
    user = crud.get_user_by_email(db, request.email)
    if not user:
        return {"message": "If this email exists, a reset link has been sent."}

    reset_token = create_access_token(data={"sub": user.email}, expires_delta=timedelta(minutes=15))
    reset_link = f"http://localhost:8080/reset-password?token={reset_token}"
    send_reset_email(user.email, reset_link)
    print(f"[DEBUG] Password reset link: {reset_link}")
    return {"message": "If this email exists, a reset link has been sent."}


@router.post("/reset-password", response_model=SuccessMessage)
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Reset password using JWT token"""
    credentials_exception = HTTPException(status_code=401, detail="Invalid or expired token")

    try:
        payload = jwt.decode(request.token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = crud.get_user_by_email(db, email)
    if not user:
        raise credentials_exception

    user.password = get_password_hash(request.new_password)
    db.commit()
    return {"message": "Password reset successful"}


# ============================================================
# 👤 PROFILE MANAGEMENT
# ============================================================

@router.get("/get_profile", response_model=UserCreate)
def get_profile(current_user: models.User = Depends(get_current_user)):
    """Get current user profile"""
    return current_user


@router.put("/update_profile", response_model=UserCreate)
def update_profile(
    update: UserCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update user profile"""
    if not update.dict(exclude_unset=True):
        raise HTTPException(status_code=400, detail="No fields provided for update")

    for key, value in update.dict(exclude_unset=True).items():
        setattr(current_user, key, value)

    db.commit()
    db.refresh(current_user)
    return current_user


# ============================================================
# 🔔 NOTIFICATION SETTINGS
# ============================================================

@router.get("/notifications", response_model=UserSettingsOut)
def get_notifications(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Get user's notification preferences"""
    settings = current_user.settings
    if not settings:
        settings = models.UserSettings(user_id=current_user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.put("/notifications", response_model=UserSettingsOut)
def update_notifications(
    update: UserSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update user notification preferences"""
    settings = current_user.settings
    if not settings:
        settings = models.UserSettings(user_id=current_user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)

    for key, value in update.dict(exclude_unset=True).items():
        setattr(settings, key, value)

    db.commit()
    db.refresh(settings)
    return settings


# ============================================================
# 💖 WISHLIST MANAGEMENT
# ============================================================

@router.get("/wishlist", response_model=List[WishlistItemOut])
def get_wishlist(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Get all wishlist items for the current user"""
    return crud.wishlist.get_user_wishlist(db, current_user.id)


@router.post("/wishlist", response_model=WishlistItemOut)
def add_wishlist_item(wishlist: WishlistCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Add an item to wishlist"""
    return crud.wishlist.add_to_wishlist(db, current_user.id, wishlist)


@router.delete("/wishlist/{product_id}", response_model=SuccessMessage)
def delete_wishlist_item(product_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Remove an item from wishlist"""
    success = crud.wishlist.remove_from_wishlist(db, current_user.id, product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found in wishlist")
    return {"message": "Item removed from wishlist"}


# ============================================================
# 🛒 CART MANAGEMENT
# ============================================================

@router.get("/cart", response_model=List[CartItemOut])
def get_cart(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Get all items in user's cart"""
    return cart_crud.get_cart_items(db, user.id)


@router.post("/cart", response_model=CartItemOut)
def add_item_to_cart(item: CartItemCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Add a product to cart"""
    return cart_crud.add_to_cart(db, user.id, item)


@router.put("/cart/{item_id}", response_model=CartItemOut)
def update_cart_item(item_id: int, update: CartItemUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Update item quantity or details in cart"""
    cart_item = cart_crud.update_cart_item(db, item_id, update)
    if not cart_item or cart_item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Item not found or not authorized")
    return cart_item


@router.delete("/cart/{item_id}", response_model=SuccessMessage)
def delete_cart_item(item_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Remove item from cart"""
    cart_item = db.query(models.cart.CartItem).filter(models.cart.CartItem.id == item_id).first()
    if not cart_item or cart_item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Item not found or not authorized")
    cart_crud.delete_cart_item(db, item_id)
    return {"message": "Item removed from cart"}


@router.delete("/cart/clear", response_model=SuccessMessage)
def clear_user_cart(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Clear all items in user's cart"""
    cart_crud.clear_cart(db, user.id)
    return {"message": "Cart cleared"}

@router.post("/orders/", response_model=order_schema.OrderOut)
def create_order(
    order: order_schema.OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new order for the current user."""
    # Attach current user ID to the order before saving
    order.user_id = current_user.id
    return crud.order.create_order(db, order)


@router.post("/orders/{order_id}/tracking")
def add_order_tracking(
    order_id: int,
    status: str,
    message: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a tracking update for a specific order."""
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found or unauthorized")

    update = crud.order.add_tracking_update(db, order_id, status, message)
    return {"detail": "Tracking updated", "data": update.status}


@router.get("/orders/{order_id}/tracking")
def get_order_tracking(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve tracking history for a specific order."""
    db_order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")

    tracking_updates = db.query(OrderTracking).filter(OrderTracking.order_id == db_order.id).all()

    return {
        "order_id": db_order.id,
        "tracking": [
            {
                "id": update.id,
                "status": update.status,
                "message": update.message,
                "timestamp": update.timestamp.isoformat(),
            }
            for update in tracking_updates
        ],
    }