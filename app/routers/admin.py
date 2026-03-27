import hashlib
import uuid

from datetime import datetime, timedelta
import time
from typing import Optional, List

from agora_token_builder.RtcTokenBuilder import Role_Attendee, RtcTokenBuilder
from fastapi import APIRouter, Depends, HTTPException, status,Body,Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models import models
from app.models.models import User, AgoraConfig, ChatRoom, AstrologerDetail, LiveChatMessage, LiveViewer
from app.schemas.authentication import AgoraConfigUpdate
from app.utils import database, config
from app.utils.authenticate import get_current_user, verify_password, create_access_token
from app.utils.database import get_db


router = APIRouter(prefix="/agora", tags=["Chat & Video Calls"])

# ✅ ---------- Pydantic Schemas ----------
class AgoraConfigBase(BaseModel):
    app_id: str
    app_certificate: Optional[str] = None
    app_name: Optional[str] = None
    environment: Optional[str] = "prod"
    status: Optional[bool] = True

class AgoraConfigResponse(AgoraConfigBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ✅ ---------- VIDEO TOKEN ----------
def generate_short_channel(u1, u2) -> str:
    """Generate a secure short 12-char channel name"""
    raw = f"{min(u1, u2)}{max(u1, u2)}".encode()
    return hashlib.md5(raw).hexdigest()[:12]


@router.get("/token/video")
async def generate_agora_video_token(
    astro_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not astro_id:
        raise HTTPException(status_code=404, detail="Astro user not found")
    astro_user_id = (
        db.query(AstrologerDetail)
        .filter(
            (AstrologerDetail.astro_id == astro_id)
        )
        .first()
    )
    astro_user_id  = astro_user_id.user_id
    # ---------- CHECK OR CREATE CHAT ROOM ----------
    room = (
        db.query(ChatRoom)
        .filter(
            (ChatRoom.customer_user_id == current_user.id),
            (ChatRoom.astrologer_id == astro_id),
            (ChatRoom.astrologer_user_id == astro_user_id ),

        )
        .first()
    )

    if not room:
        # user → astrologer (ONE DIRECTION ONLY)
        room = ChatRoom(
            customer_user_id=current_user.id,
            astrologer_id=astro_id,
            astrologer_user_id=astro_user_id

        )

        db.add(room)
        db.commit()
        db.refresh(room)

    # ---------- GET ACTIVE AGORA CONFIG ----------
    config = db.query(AgoraConfig).filter(AgoraConfig.status == 1).first()
    if not config:
        raise HTTPException(status_code=404, detail="Active Agora configuration not found.")

    # ---------- CHANNEL NAME (MUST BE SAME FOR BOTH) ----------
    channel_name = generate_short_channel(current_user.id, astro_id)

    expire_seconds = 15 * 60
    privilege_expiry = int(time.time()) + expire_seconds

    # ---------- TOKENS ----------
    user_token = RtcTokenBuilder.buildTokenWithAccount(
        config.app_id,
        config.app_certificate,
        channel_name,
        current_user.id,
        Role_Attendee,
        privilege_expiry,
    )

    astro_token = RtcTokenBuilder.buildTokenWithAccount(
        config.app_id,
        config.app_certificate,
        channel_name,
        astro_id,
        Role_Attendee,
        privilege_expiry,
    )

    return {
        "channelName": channel_name,
        "appID": config.app_id,
        "expireIn": expire_seconds,
        "user_id": current_user.id,
        "astrologer_id": astro_id,
        "user_token": user_token,
        "astrologer_token": astro_token,
    }

@router.get("/token/video/test")
async def generate_agora_video_token_test(
    astro_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not astro_id:
        raise HTTPException(status_code=404, detail="Astro user not found")
    astro_user_id = (
        db.query(AstrologerDetail)
        .filter(
            (AstrologerDetail.astro_id == astro_id)
        )
        .first()
    )
    astro_user_id  = astro_user_id.user_id
    # ---------- CHECK OR CREATE CHAT ROOM ----------
    room = (
        db.query(ChatRoom)
        .filter(
            (ChatRoom.customer_user_id == current_user.id),
            (ChatRoom.astrologer_id == astro_id),
            (ChatRoom.astrologer_user_id == astro_user_id ),

        )
        .first()
    )

    if not room:
        # user → astrologer (ONE DIRECTION ONLY)
        room = ChatRoom(
            customer_user_id=current_user.id,
            astrologer_id=astro_id,
            astrologer_user_id=astro_user_id

        )

        db.add(room)
        db.commit()
        db.refresh(room)

    # ---------- GET ACTIVE AGORA CONFIG ----------
    config = db.query(AgoraConfig).filter(AgoraConfig.status == 1).first()
    if not config:
        raise HTTPException(status_code=404, detail="Active Agora configuration not found.")

    # ---------- CHANNEL NAME (MUST BE SAME FOR BOTH) ----------
    channel_name = generate_short_channel(current_user.id, astro_id)

    expire_seconds = 15 * 60
    privilege_expiry = int(time.time()) + expire_seconds

    # ---------- TOKENS ----------
    user_token = RtcTokenBuilder.buildTokenWithAccount(
        config.app_id,
        config.app_certificate,
        channel_name,
        current_user.id,
        Role_Attendee,
        privilege_expiry,
    )



    return {
        "channelName": channel_name,
        "appID": config.app_id,
        "expireIn": expire_seconds,
        "user_id": current_user.id,
        "astrologer_id": astro_id,
        "user_token": user_token,
        "astrologer_token": user_token,
    }


@router.get("/token/voice")
async def generate_agora_voice_token(
    other_user_id: str,  # <-- this is USERS.ID from frontend
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not other_user_id:
        raise HTTPException(status_code=404, detail="Target user not found")

    # ---------- IDENTIFY USER & ASTRO ----------
    if current_user.role == "astrologer":
        astrologer = (
            db.query(AstrologerDetail)
            .filter(AstrologerDetail.user_id == current_user.id)
            .first()
        )
        if not astrologer:
            raise HTTPException(status_code=404, detail="Astrologer profile not found")

        user_id = other_user_id
        astrologer_id = astrologer.astro_id

    else:
        astrologer = (
            db.query(AstrologerDetail)
            .filter(AstrologerDetail.user_id == other_user_id)
            .first()
        )
        if not astrologer:
            raise HTTPException(status_code=404, detail="Astrologer not found")

        user_id = current_user.id
        astrologer_id = astrologer.astro_id

    # ---------- CHECK OR CREATE CHAT ROOM ----------
    room = (
        db.query(ChatRoom)
        .filter(
            ChatRoom.customer_user_id == user_id,
            ChatRoom.astrologer_id == astrologer_id
        )
        .first()
    )

    if not room:
        room = ChatRoom(
            id=f"room_{uuid.uuid4().hex}",
            customer_user_id=user_id,
            astrologer_id=astrologer_id
        )

        db.add(room)
        db.commit()
        db.refresh(room)

    # ---------- AGORA CONFIG ----------
    config = db.query(AgoraConfig).filter(AgoraConfig.status == True).first()
    if not config:
        raise HTTPException(status_code=404, detail="Active Agora configuration not found")

    channel_name = generate_short_channel(str(user_id), str(astrologer_id))

    expire_seconds = 15 * 60
    privilege_expiry = int(time.time()) + expire_seconds

    token = RtcTokenBuilder.buildTokenWithAccount(
        config.app_id,
        config.app_certificate,
        channel_name,
        str(current_user.id),
        Role_Attendee,
        privilege_expiry,
    )

    return {
        "voice_token": token,
        "channelName": channel_name,
        "timer": expire_seconds,
        "user": current_user.id,
        "room_id": room.id,
        "appID": config.app_id,
    }



import time

# ---------- Helper functions ----------
def channel_for_astro(astro: AstrologerDetail) -> str:
    """
    Generate unique channel name for astrologer live session
    Format: live_<first8_of_astro_id>_<timestamp>
    """
    base = astro.astro_id[:8]
    ts = int(time.time())
    return f"live_{base}_{ts}"


def build_rtc_token(app_id: str, app_cert: str, channel: str, account: str, role: str = "audience", expire_seconds: int = 7200) -> str:
    """
    Build RTC token for host/viewer
    """
    try:
        from agora_token_builder.RtcTokenBuilder import Role_Publisher
    except:
        Role_Publisher = None

    expiry = int(time.time()) + (expire_seconds or 7200)

    if role == "host" and Role_Publisher:
        agora_role = Role_Publisher
    else:
        agora_role = Role_Attendee

    return RtcTokenBuilder.buildTokenWithAccount(
        app_id,
        app_cert,
        channel,
        str(account),
        agora_role,
        expiry
    )

@router.post("/live/start")
def start_live(
    astrologer_id: str,
    ttlSeconds: int = 3600,
    db: Session = Depends(database.get_db),
):
    """
    Start live session for astrologer and return Agora channel + RTC token.
    Works even with App Certificate enabled.
    """

    # --- 1️⃣ Fetch astrologer ---
    astro = db.query(models.AstrologerDetail).filter(models.AstrologerDetail.astro_id == astrologer_id).first()
    if not astro:
        raise HTTPException(status_code=404, detail="Astrologer not found")

    # --- 2️⃣ Check if already live ---
    if getattr(astro, "isLive", False):
        return {
            "status": False,
            "message": "Already live",
            "channelName": getattr(astro, "liveChannel", None),
            "appID": None,
            "rtc_token": getattr(astro, "rtcToken", None),
            "role": "host",
        }

    # --- 3️⃣ Get active Agora config ---
    agora_config = db.query(models.AgoraConfig).filter(models.AgoraConfig.status == True).order_by(models.AgoraConfig.id.desc()).first()
    if not agora_config:
        raise HTTPException(status_code=500, detail="No active Agora configuration found")

    appId = agora_config.app_id
    appCertificate = agora_config.app_certificate

    # --- 4️⃣ Generate Agora channel & token ---
    channel = f"live_{astrologer_id}_{int(time.time())}"
    uid = 0
    role = 1  # broadcaster
    currentTimestamp = int(time.time())
    expireTimestamp = currentTimestamp + ttlSeconds

    token = RtcTokenBuilder.buildTokenWithUid(
        appId, appCertificate, channel, uid, role, expireTimestamp
    )

    # --- 5️⃣ Save session info ---
    astro.isLive = True
    astro.liveChannel = channel
    astro.liveStartedAt = datetime.utcnow()
    astro.liveExpiresAt = datetime.utcnow() + timedelta(seconds=ttlSeconds)
    astro.rtcToken = token
    db.commit()
    db.refresh(astro)

    # --- 6️⃣ Return response ---
    return {
        "status": True,
        "message": "Live started successfully",
        "channelName": channel,
        "appID": appId,
        "rtc_token": token,
        "role": "host",
        "expireIn": ttlSeconds,
    }




@router.post("/live/join")
async def agora_live_join(
    astro_id: str = Body(...),
    user_id: Optional[str] = Body(None),
    db: Session = Depends(get_db)
):
    """
    Viewer joins a live stream. Generates a VALID Agora Audience token.
    """

    # 1. Get Astro + Validate Live
    astro = db.query(AstrologerDetail).filter(
        AstrologerDetail.astro_id == astro_id
    ).first()

    if not astro or not astro.isLive or not astro.liveChannel:
        raise HTTPException(404, "Live not found or inactive")

    channel = astro.liveChannel

    # 2. Load correct Agora config
    config = db.query(AgoraConfig).filter(AgoraConfig.status == True).first()
    if not config:
        raise HTTPException(500, "Active Agora configuration not found")

    app_id = config.app_id.strip()
    app_cert = config.app_certificate.strip()

    # 3. Agora required values
    uid = 0        # Audience ALWAYS uses UID = 0
    role = 2       # 1 = HOST, 2 = AUDIENCE
    expire_seconds = 2 * 60 * 60
    expire_timestamp = int(time.time()) + expire_seconds

    # 4. Generate RTC Token
    try:
        rtc_token = RtcTokenBuilder.buildTokenWithUid(
            app_id,
            app_cert,
            channel,
            uid,
            role,
            expire_timestamp
        )
    except Exception as e:

        raise HTTPException(500, "Failed to generate token")

    # 5. Save viewer join entry
    viewer = LiveViewer(
        live_channel=channel,
        astrologer_astro_id=astro.astro_id,
        viewer_user_id=user_id,
        joined_at=datetime.utcnow()
    )
    db.add(viewer)
    db.commit()
    db.refresh(viewer)



    return {
        "status": True,
        "channelName": channel,
        "rtc_token": rtc_token,
        "viewer_record_id": viewer.id
    }




@router.post("/live/leave")
async def agora_live_leave(
    astro_id: str = Body(...),
    user_id: Optional[str] = Body(None),
    db: Session = Depends(get_db)
):
    """
    Viewer leaves live. Marks left_at on the latest join record for this user (if found).
    """
    astro = db.query(AstrologerDetail).filter(AstrologerDetail.astro_id == astro_id).first()
    if not astro or not astro.isLive or not astro.liveChannel:
        raise HTTPException(status_code=404, detail="Live not found or not active")

    channel = astro.liveChannel

    if user_id:
        record = (db.query(LiveViewer)
                    .filter(LiveViewer.live_channel == channel, LiveViewer.viewer_user_id == user_id, LiveViewer.left_at.is_(None))
                    .order_by(LiveViewer.joined_at.desc())
                    .first())
        if record:
            record.left_at = datetime.utcnow()
            db.add(record)
            db.commit()
            return {"status": True, "message": "Leave recorded", "viewer_record_id": record.id}

    # if guest/no record found -> best-effort no-op
    return {"status": True, "message": "No join record found for given user (or guest)"}


@router.post("/live/end")
def end_live(
    astrologer_id: str,
    db: Session = Depends(get_db),
):
    """
    End live session for astrologer by astrologer_id.
    """
    astro = (
        db.query(models.AstrologerDetail)
        .filter(models.AstrologerDetail.astro_id == astrologer_id)
        .first()
    )

    if not astro:
        raise HTTPException(status_code=404, detail="Astrologer not found")

    if not astro.isLive:
        return {"status": False, "message": "No active live session for this astrologer"}

    channel = astro.liveChannel

    # Mark astrologer as not live
    astro.isLive = False
    astro.liveChannel = None
    astro.liveStartedAt = None
    astro.liveExpiresAt = None
    astro.rtcToken = None
    db.add(astro)
    db.commit()

    # Mark any viewers as having left
    db.query(models.LiveViewer).filter(
        models.LiveViewer.live_channel == channel,
        models.LiveViewer.left_at.is_(None)
    ).update({"left_at": datetime.utcnow()})
    db.commit()

    return {
        "status": True,
        "message": "Live ended successfully",
        "channelName": channel
    }


@router.get("/live/list")
async def agora_live_list(db: Session = Depends(get_db)):
    """
    List all active lives (full astrologer card per your 'D' selection).
    """
    lives = db.query(AstrologerDetail).filter(AstrologerDetail.isLive == True).all()
    result = []
    for a in lives:
        result.append({
            "astro_id": a.astro_id,
            "name": a.name,
            "profileImage": a.profileImage,
            "liveChannel": a.liveChannel,
            "liveStartedAt": a.liveStartedAt,
            # full card fields you asked for (expand as needed)
            "primarySkill": a.primarySkill,
            "languageKnown": a.languageKnown,
            "experienceInYears": a.experienceInYears,
            "currentCity": a.currentCity,
            "loginBio": a.loginBio,
            "videoCallRate": a.videoCallRate,
            "isChatEnabled": getattr(a, "isChatEnabled", True),
        })
    return result


@router.get("/live/chat/history")
async def agora_live_chat_history(live_channel: str, limit: int = 50, db: Session = Depends(get_db)):
    """
    Return last `limit` chat messages for the live channel (descending by created_at).
    """
    msgs = (db.query(LiveChatMessage)
              .filter(LiveChatMessage.live_channel == live_channel)
              .order_by(LiveChatMessage.created_at.desc())
              .limit(limit)
              .all())
    history = []
    for m in reversed(msgs):
        history.append({
            "id": m.id,
            "sender_user_id": m.sender_user_id,
            "sender_name": m.sender_name,
            "message": m.message,
            "created_at": m.created_at,
        })
    return {"live_channel": live_channel, "messages": history}







