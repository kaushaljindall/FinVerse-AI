"""
api/websocket/stream.py

WebSocket endpoint for real-time agent streaming.

Protocol:
  Client connects → server accepts
  Client sends: {"query": "..."}
  Server streams: StreamEvent JSON objects
  Server sends COMPLETE event
  Connection may remain open for follow-up queries (future)
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.logger import get_logger
from services.agent_service import handle_query

logger = get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/stream")
async def stream_endpoint(websocket: WebSocket) -> None:
    """
    Primary WebSocket endpoint.

    Each connection gets a unique session_id. The connection stays alive
    and can accept multiple sequential queries (stateless per query for now).
    """
    session_id = str(uuid.uuid4())
    await websocket.accept()
    logger.info("[WS] Client connected | session=%s | client=%s", session_id, websocket.client)

    try:
        while True:
            raw = await websocket.receive_text()

            # ── Parse message ──────────────────────────────────────────────
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_text(
                    json.dumps({"event": "error", "message": "Invalid JSON payload."})
                )
                continue

            query = payload.get("query", "").strip()
            if not query:
                await websocket.send_text(
                    json.dumps({"event": "error", "message": "Field 'query' is required."})
                )
                continue

            # ── Dispatch to service layer ──────────────────────────────────
            await handle_query(
                websocket=websocket,
                raw_query=query,
                session_id=session_id,
            )

    except WebSocketDisconnect:
        logger.info("[WS] Client disconnected | session=%s", session_id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("[WS] Unexpected error | session=%s | %s", session_id, exc)
        try:
            await websocket.close(code=1011)
        except Exception:  # noqa: BLE001
            pass
