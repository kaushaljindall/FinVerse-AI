"""
api/websocket/stream.py

WebSocket endpoint for Phase 2 real-time multi-agent streaming.

Protocol (client → server):
  { "query": "...", "user_id": "u_001" }   ← query message
  { "type": "ping" }                         ← heartbeat

Protocol (server → client):
  StreamEvent JSON objects (thinking / action / result / error / complete)

The connection persists across multiple queries in one session.
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.logger import get_logger
from services.agent_service import handle_query
from services.event_service import manager

logger = get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/stream")
async def stream_endpoint(websocket: WebSocket) -> None:
    """
    Primary WebSocket endpoint for Phase 2/6.

    Extracted session/user to allow connections to bind to EventService ConnectionManager.
    """
    session_id = str(uuid.uuid4())
    
    # Wait for the first message to establish the connection user_id
    await websocket.accept()
    
    user_id = None
    try:
        # Wait for the first message to establish the connection user_id
        raw_auth = await websocket.receive_text()
        payload = json.loads(raw_auth)
        user_id = payload.get("user_id")
        if not user_id:
            await websocket.send_text(json.dumps({"event": "error", "message": "Missing user_id for authentication"}))
            await websocket.close()
            return
            
        await manager.connect(websocket, user_id)
        
        logger.info(
            "[WS] Client connected | session=%s | user=%s | client=%s",
            session_id, user_id, websocket.client,
        )

        while True:
            raw = await websocket.receive_text()

            # ── Parse message ──────────────────────────────────────────────
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"event": "error", "message": "Invalid JSON", "session_id": session_id}))
                continue

            # ── Heartbeat ping (client-initiated keepalive) ─────────────────
            if payload.get("type") == "ping":
                await websocket.send_text(json.dumps({"event": "ping", "message": "pong", "session_id": session_id}))
                continue

            # ── Query message ───────────────────────────────────────────────
            query = payload.get("query", "").strip()
            if not query:
                await websocket.send_text(json.dumps({"event": "error", "message": "Field 'query' is required.", "session_id": session_id}))
                continue

            logger.info("[WS] Query received | session=%s | user=%s | query='%s'", session_id, user_id, query[:80])

            # ── Dispatch to Phase 2 service layer ─────────────────────────
            await handle_query(
                websocket=websocket,
                raw_query=query,
                session_id=session_id,
                user_id=user_id,
            )

    except WebSocketDisconnect:
        logger.info("[WS] Client disconnected | session=%s", session_id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("[WS] Unexpected error | session=%s | %s", session_id, exc)
    finally:
        if user_id:
            await manager.disconnect(websocket, user_id)
        try:
            await websocket.close()
        except:
            pass
