"""
services/agent_service.py

Service layer between the WebSocket handler and the Phase 2 multi-agent orchestrator.

Responsibilities:
  - Validate and sanitise incoming queries
  - Create and manage StreamEmitter instances
  - Invoke the multi-agent orchestrator (search + budget + fraud + explanation)
  - Emit the final COMPLETE event with structured output
  - Persist agent run logs to JSON storage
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
    user_id: str = "u_001",
) -> AgentState:
    """
    Orchestrate a full Phase 2 multi-agent run for a user query.

    Steps:
    1. Sanitise query
    2. Create StreamEmitter
    3. Run multi-agent pipeline (orchestrate → parallel → explanation)
    4. Emit COMPLETE event with final_decision
    5. Persist run log

    Args:
        websocket:  Active WebSocket connection.
        raw_query:  Raw user query string.
        session_id: WebSocket session identifier.
        user_id:    User whose financial data to load (default: u_001).

    Returns:
        Final AgentState.
    """
    session_id = session_id or str(uuid.uuid4())
    query = sanitise_query(raw_query)

    if not query:
        emitter = StreamEmitter(websocket, session_id=session_id)
        await emitter.error("Query must not be empty.", step="validation")
        return {}  # type: ignore[return-value]

    logger.info(
        "[AgentService] ▶ New query | session=%s | user=%s | query='%s'",
        session_id, user_id, query[:80],
    )

    emitter = StreamEmitter(websocket, session_id=session_id)
    final_state: AgentState = {}  # type: ignore[assignment]

    try:
        final_state = await run_agent(
            query=query,
            emitter=emitter,
            session_id=session_id,
            user_id=user_id,
        )

        # ── Assemble COMPLETE payload ───────────────────────────────────────
        final_decision = final_state.get("final_decision") or {}
        steps = final_state.get("steps_taken", [])
        agent_errors = final_state.get("agent_errors", {})

        # Include partial data if some agents failed
        budget_status = final_state.get("budget_status", {})
        fraud_score = final_state.get("fraud_score", {})

        complete_data = {
            "session_id": session_id,
            "user_id": user_id,
            "steps": steps,
            "answer": final_state.get("final_answer"),
            # Primary structured output (from Explanation Agent)
            "structured_output": final_decision if final_decision else {
                "product_options": (final_state.get("processed_data") or {}).get("products", []),
                "best_choice": (final_state.get("processed_data") or {}).get("best_choice", ""),
                "budget_status": budget_status,
                "fraud_risk": {
                    "risk_level": fraud_score.get("risk_level", "unknown"),
                    "reason": fraud_score.get("reason", ""),
                },
                "explanation": final_state.get("final_answer", ""),
            },
            "agent_errors": agent_errors,
            "agents_succeeded": [
                a for a in ("search", "budget", "fraud", "explanation")
                if a not in agent_errors
            ],
        }

        await emitter.complete(
            message="FinVerse AI multi-agent analysis complete.",
            data=complete_data,
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception("[AgentService] Unhandled error: %s", exc)
        await emitter.error(f"Internal server error: {exc}", step="agent_service")
        final_state = {"error": str(exc), "session_id": session_id}  # type: ignore

    # ── Persist run log ─────────────────────────────────────────────────────
    try:
        log_entry = {
            "session_id": session_id,
            "user_id": user_id,
            "query": query,
            "steps": final_state.get("steps_taken", []),
            "answer": final_state.get("final_answer"),
            "final_decision": final_state.get("final_decision"),
            "budget_status": final_state.get("budget_status"),
            "fraud_score": final_state.get("fraud_score"),
            "agent_errors": final_state.get("agent_errors", {}),
            "error": final_state.get("error"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await append_log(log_entry)
    except Exception as log_exc:
        logger.warning("[AgentService] Failed to persist log: %s", log_exc)

    return final_state
