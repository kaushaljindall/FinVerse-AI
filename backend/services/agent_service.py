"""
services/agent_service.py

Service layer between the WebSocket handler and the agent orchestrator.

Responsibilities:
  - Validate and sanitise incoming queries
  - Create and manage StreamEmitter instances
  - Invoke the agent orchestrator
  - Persist agent run logs to JSON storage
  - Emit the final COMPLETE event

This layer guarantees that the WS handler never instantiates agents directly
and the orchestrator never touches storage directly.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import WebSocket

from agents.orchestrator import run_agent
from agents.state import AgentState
from core.config import settings
from core.logger import get_logger
from streaming.emitter import StreamEmitter
from utils.helpers import sanitise_query
from utils.storage import append_log

logger = get_logger(__name__)


async def handle_query(
    websocket: WebSocket,
    raw_query: str,
    session_id: str | None = None,
) -> AgentState:
    """
    Orchestrate a full agent run for a user query.

    1. Sanitise query
    2. Create emitter
    3. Run agent pipeline
    4. Emit COMPLETE event
    5. Persist run log

    Args:
        websocket:  Active WebSocket connection.
        raw_query:  Raw user query string.
        session_id: WebSocket session identifier.

    Returns:
        Final AgentState.
    """
    session_id = session_id or str(uuid.uuid4())
    query = sanitise_query(raw_query)

    if not query:
        emitter = StreamEmitter(websocket, session_id=session_id)
        await emitter.error("Query must not be empty.", step="validation")
        return {}  # type: ignore[return-value]

    logger.info("[AgentService] New query | session=%s | query='%s'", session_id, query[:80])

    emitter = StreamEmitter(websocket, session_id=session_id)

    try:
        final_state = await run_agent(
            query=query,
            emitter=emitter,
            session_id=session_id,
        )
        await emitter.complete(
            message="FinVerse AI analysis complete.",
            data={
                "session_id": session_id,
                "steps": final_state.get("steps_taken", []),
                "answer": final_state.get("final_answer"),
            },
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("[AgentService] Unhandled error: %s", exc)
        await emitter.error(f"Internal server error: {exc}", step="agent_service")
        final_state = {"error": str(exc), "session_id": session_id}

    # ── Persist log ────────────────────────────────────────────────────────
    log_entry = {
        "session_id": session_id,
        "query": query,
        "steps": final_state.get("steps_taken", []),
        "answer": final_state.get("final_answer"),
        "error": final_state.get("error"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await append_log(log_entry)

    return final_state
