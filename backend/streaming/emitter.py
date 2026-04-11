"""
streaming/emitter.py

The StreamEmitter is the single interface for sending events over a WebSocket.
Agents and services never touch the `websocket` object directly — they use
the emitter. This decouples transport from logic and makes testing trivial.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import WebSocket
from starlette.websockets import WebSocketState

from core.logger import get_logger
from streaming.event_types import (
    StreamEvent,
    make_action,
    make_complete,
    make_error,
    make_ping,
    make_result,
    make_thinking,
)

logger = get_logger(__name__)


class StreamEmitter:
    """
    Wraps a WebSocket and provides typed emit methods.

    Usage:
        emitter = StreamEmitter(ws, session_id="abc")
        await emitter.thinking("Analyzing your query…", step="planning")
        await emitter.action("Fetching market data…", step="searching")
        await emitter.result("Here is what I found.", data={...})
        await emitter.complete()
    """

    def __init__(self, websocket: WebSocket, session_id: str | None = None) -> None:
        self._ws = websocket
        self._session_id = session_id

    # ── Low-level send ─────────────────────────────────────────────────────

    async def _send(self, event: StreamEvent) -> None:
        """Send a serialized event; silently swallows closed-connection errors."""
        if self._ws.client_state != WebSocketState.CONNECTED:
            logger.debug("Attempted to send on a disconnected WebSocket — skipping.")
            return
        try:
            await self._ws.send_text(event.to_json())
        except Exception as exc:  # noqa: BLE001
            logger.warning("StreamEmitter._send failed: %s", exc)

    # ── Public emit API ────────────────────────────────────────────────────

    async def thinking(self, message: str, step: str | None = None, data: Any = None) -> None:
        await self._send(make_thinking(message, step=step, data=data, session_id=self._session_id))

    async def action(self, message: str, step: str | None = None, data: Any = None) -> None:
        await self._send(make_action(message, step=step, data=data, session_id=self._session_id))

    async def result(self, message: str, step: str | None = None, data: Any = None) -> None:
        await self._send(make_result(message, step=step, data=data, session_id=self._session_id))

    async def error(self, message: str, step: str | None = None, data: Any = None) -> None:
        await self._send(make_error(message, step=step, data=data, session_id=self._session_id))

    async def complete(self, message: str = "Agent run complete.", data: Any = None) -> None:
        await self._send(make_complete(message, data=data, session_id=self._session_id))

    async def ping(self) -> None:
        await self._send(make_ping(session_id=self._session_id))

    # ── Utility ────────────────────────────────────────────────────────────

    async def emit_with_delay(
        self,
        coro,  # awaitable emit method (e.g. self.thinking)
        message: str,
        delay: float = 0.0,
        **kwargs,
    ) -> None:
        """Emit an event after an optional delay (creates streaming feel)."""
        if delay > 0:
            await asyncio.sleep(delay)
        await coro(message, **kwargs)
