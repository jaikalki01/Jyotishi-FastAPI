import hashlib
from datetime import datetime, timedelta
import requests
import pytz
from app.models.models import AstrologerDetail, User
from fastapi import BackgroundTasks
from app.constants.roles import UserRole
import random
from app.models.models import LoginOTP

from fastapi_mail import FastMail, MessageSchema
from app.constants.role_permissions import ROLE_PERMISSIONS

from jose import jwt, JWTError, ExpiredSignatureError
from sqlalchemy.orm import Session
from fastapi import HTTPException, Depends, status

from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext

from app.models.models import User, CustomerDetail
from app.utils.database import get_db

# India timezone
india_tz = pytz.timezone('Asia/Kolkata')

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT config
SECRET_KEY = "youggigigi867564secret_key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 43200  # 30 days

# OAuth2 Password Bearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")



# ------------------------
# Password utils
# ------------------------
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# ------------------------
# JWT utils
# ------------------------
def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sub = payload.get("sub")
        if not sub:
            raise credentials_exception
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except JWTError:
        raise credentials_exception

    # ✅ USER-ID BASED AUTH (FINAL)
    user = db.query(User).filter(User.id == str(sub)).first()

    if not user:
        raise credentials_exception

    return user






# ------------------------
# User utils
# ------------------------
def get_user(db: Session, email: str = None, contact: str = None, country_code: str = None):
    if email:
        return db.query(User).filter(User.email == email).first()

    if contact and country_code:
        user = db.query(User).join(CustomerDetail).filter(
            User.contactNo == contact,
            CustomerDetail.country_code == country_code
        ).first()
        if user:
            return user
        return db.query(User).filter(User.contactNo == contact).first()

    return None


def authenticate_user(db: Session, username: str, password: str):
    if "@" in username:
        user = get_user(db=db, email=username)
    elif "-" in username:  # e.g. +91-8454078187
        country_code, contact = username.split("-")
        user = get_user(db=db, contact=contact, country_code=country_code)
    else:
        return None

    if not user or not verify_password(password, user.password):
        return None
    return user


# ------------------------
# Astrologer utils
# ------------------------
def authenticate_astro(db: Session, username: str, password: str):
    if "@" in username:
        astro = db.query(User).filter(User.email == username, User.role == "astrologer").first()
    else:
        astro = db.query(User).filter(User.contactNo == username, User.role == "astrologer").first()

    if not astro or not verify_password(password, astro.password):
        return None
    return astro


def get_astro(db: Session, contact: str, country_code: str):
    return db.query(User).filter(
        User.contactNo == contact,
        User.countryCode == country_code,
        User.role == "astrologer"
    ).first()

def require_permissions(*required_permissions):
    def checker(current_user: User = Depends(get_current_user)):

        if not current_user.role:
            raise HTTPException(403, "Role missing")

        try:
            role = UserRole(current_user.role)
        except ValueError:
            raise HTTPException(
                status_code=403,
                detail=f"Invalid role: {current_user.role}"
            )

        role_permissions = ROLE_PERMISSIONS.get(role, set())

        if not set(required_permissions).issubset(role_permissions):
            raise HTTPException(
                status_code=403,
                detail="Permission denied"
            )

        return current_user
    return checker
# OTP utils
# ------------------------
# def send_otp_whatsapp(mobile: str, otp: str) -> bool:
#     url = "http://148.251.129.118/wapp/api/send"
#     payload = {
#         "apikey": "c26b5da4b3e9485cbf3413df31080450",
#         "mobile": mobile,
#         "msg": f"Your OTP for mobile application Umeed App is {otp} - Umeed App"
#     }
#     response = requests.get(url, params=payload, timeout=20)
#     print("OTP SMS Response:", response.status_code, response.text)
#     return response.status_code == 200
#
#



def send_otp_sms(mobile: str, otp: str) -> bool:
    clean_mobile = mobile.replace("+", "").strip()

    # ✅ If 10 digit number, add India code
    if len(clean_mobile) == 10:
        clean_mobile = "91" + clean_mobile

    # ✅ Now India route will work
    if clean_mobile.startswith("91"):
        url = "http://sms.messageindia.in/v2/sendSMS"
        payload = {
            "username": "sameerji",
            "message": f"<#> Your OTP for mobile application jyotishionline login is {otp}\nXqORtT1jpdH jyotishi online",
            "sendername": "JYTSHI",
            "smstype": "TRANS",
            "numbers": clean_mobile,
            "apikey": "242d4043-4734-4ae8-acb6-bcbb5b855bcc",
            "peid": "1701175032658751812",
            "templateid": "1707175048832142304"
        }
    else:
        url = "http://148.251.129.118/wapp/api/send"
        payload = {
            "apikey": "c26b5da4b3e9485cbf3413df31080450",
            "mobile": clean_mobile,
            "msg": f"Your OTP for mobile application jyotishionline login is {otp} Umeed App"
        }

    response = requests.get(url, params=payload, timeout=20)
    # print("OTP SMS Response:", response.status_code, response.text)
    return response.status_code == 200






def decode_access_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

def get_current_astrologer(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "astrologer":
        raise HTTPException(status_code=403, detail="Not authorized as astrologer")

    astro = db.query(AstrologerDetail).filter(AstrologerDetail.user_id == user.id).first()
    if not astro:
        raise HTTPException(status_code=403, detail="Astrologer profile not found")

    return astro.astro_id

otp_store = {}
def generate_otp():
    return str(random.randint(100000, 999999))

def save_otp(db: Session, mobile: str, otp: str, expiry_minutes: int):
    # Invalidate old OTPs
    db.query(LoginOTP).filter(
        LoginOTP.mobile == mobile,
        LoginOTP.is_verified == False
    ).update({"is_verified": True})

    expires_at = datetime.now() + timedelta(minutes=expiry_minutes)

    otp_record = LoginOTP(
        mobile=mobile,
        otp=otp,
        expires_at=expires_at,
        is_verified=False
    )

    db.add(otp_record)
    db.commit()
def verify_otp(email: str, otp: str):
    record = otp_store.get(email)
    if not record:
        return False

    if datetime.utcnow() > record["expires_at"]:
        del otp_store[email]
        return False

    if record["otp"] != otp:
        return False

    del otp_store[email]
    return True