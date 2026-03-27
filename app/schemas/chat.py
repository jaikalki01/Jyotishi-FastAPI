# app/schemas/chat.py
from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, List
from datetime import datetime
# schemas/chat.py
from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, List
from datetime import datetime


class ChatMessageCreate(BaseModel):
    room_id: str
    content: str
    metadata: Optional[Dict] = None


class ChatMessageOut(BaseModel):
    id: int
    room_id: str
    sender_user_id: str
    receiver_user_id: str
    content: str
    meta_data: Optional[Dict]
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatHistoryResponse(BaseModel):
    messages: List[ChatMessageOut]
    page: int
    size: int
    total: int


class LastMessageOut(BaseModel):
    id: int
    room_id: str
    sender_user_id: str
    receiver_user_id: str
    content: str
    created_at: datetime
    is_read: bool

