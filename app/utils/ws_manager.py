from typing import Dict, Set
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(user_id, set()).add(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket):
        conns = self.active_connections.get(user_id)
        if conns and websocket in conns:
            conns.remove(websocket)
            if not conns:
                del self.active_connections[user_id]

    async def send_personal_message(self, user_id: str, payload: dict):
        for ws in list(self.active_connections.get(user_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id, ws)

    async def send_to_many(self, user_ids: list[str], payload: dict):
        for uid in user_ids:
            await self.send_personal_message(uid, payload)

    async def broadcast(self, payload: dict):
        for uid in list(self.active_connections.keys()):
            await self.send_personal_message(uid, payload)

    def is_online(self, user_id: str) -> bool:
        return user_id in self.active_connections


# ✅ THIS LINE WAS MISSING
manager = ConnectionManager()
