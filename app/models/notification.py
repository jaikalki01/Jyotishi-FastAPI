from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.types import JSON
from app.models.models import Base

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(String(100), nullable=False)     # astrologer id
    recipient_role = Column(String(50), nullable=False)    # 'astrologer'
    title = Column(String(500))
    body = Column(String(2000))
    screen = Column(String(200), nullable=True)            # deep screen code (NEW_CALL_REQUEST etc)
    data = Column(JSON, nullable=True)                     # JSON payload
    fcm_token = Column(String(512), nullable=True)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())