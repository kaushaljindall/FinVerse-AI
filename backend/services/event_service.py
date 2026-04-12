import json
import asyncio
from typing import Dict, List, Any
from fastapi import WebSocket
from core.logger import get_logger

logger = get_logger(__name__)

class ConnectionManager:
    def __init__(self):
        # Maps user_id to a list of active websocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, user_id: str):
        async with self.lock:
            if user_id not in self.active_connections:
                self.active_connections[user_id] = []
            self.active_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected. Total clients for user: {len(self.active_connections[user_id])}")

    async def disconnect(self, websocket: WebSocket, user_id: str):
        async with self.lock:
            if user_id in self.active_connections:
                self.active_connections[user_id].remove(websocket)
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
        logger.info(f"User {user_id} disconnected.")

    async def send_personal_message(self, message: dict, user_id: str):
        payload = json.dumps(message)
        async with self.lock:
            connections = self.active_connections.get(user_id, [])
        for connection in connections:
            try:
                await connection.send_text(payload)
            except Exception as e:
                logger.warning(f"Error sending message to user {user_id}: {e}")

manager = ConnectionManager()

async def stream_proactive_alert(user_id: str, alert: dict):
    """
    Called by transactions.py to stream proactive insights to the user dashboard instantly.
    """
    event_payload = {
        "event": "alert",
        "agent": "behavior",
        "message": f"[{alert['type'].upper()}] {alert['message']}",
        "raw_data": alert,
        "is_proactive": True
    }
    await manager.send_personal_message(event_payload, user_id)

async def stream_transaction_event(user_id: str, tx: dict):
    """
    Stream that a new transaction was recorded.
    """
    event_payload = {
        "event": "action",
        "agent": "transaction",
        "message": f"New transaction detected: ₹{tx['amount']} at {tx['merchant']}",
        "raw_data": tx,
        "is_proactive": True
    }
    await manager.send_personal_message(event_payload, user_id)
