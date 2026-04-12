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

from execution.runner import run_pipeline
from agents.state import AgentState
from core.config import settings
from core.logger import get_logger
from services.user_service import load_user_memory, get_proactive_insights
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
        # ── Pre-load user memory and stream proactive insights ──────────────
        await emitter.thinking(
            "🧠 Loading user profile...",
            step="user_memory",
        )
        try:
            memory = await load_user_memory(user_id)
            proactive_alerts = await get_proactive_insights(user_id)
            bp = memory.get("behavior_patterns", {})
            await emitter.action(
                f"📊 Profile loaded | Avg transaction: ₹{bp.get('avg_transaction', 0):,.0f} | "
                f"Trend: {bp.get('spending_trend', 'stable')} | "
                f"Alerts: {len(proactive_alerts)}",
                step="user_memory",
                data={
                    "behavior_patterns": bp,
                    "proactive_alerts": proactive_alerts[:3],
                },
            )
            # Emit proactive alerts immediately so user sees them before analysis
            if proactive_alerts:
                for alert in proactive_alerts[:2]:
                    await emitter.action(
                        alert["message"],
                        step="proactive_alert",
                        data=alert,
                    )
        except Exception as mem_exc:
            logger.warning("[AgentService] Memory pre-load failed (non-fatal): %s", mem_exc)

        final_state = await run_pipeline(
            query=query,
            emitter=emitter,
            session_id=session_id,
            user_id=user_id,
        )

        # ── Assemble COMPLETE payload ───────────────────────────────────────
        decision = final_state.get("decision") or {}
        steps = final_state.get("steps_taken", [])
        agent_errors = final_state.get("agent_errors", {})

        # Include partial data if some agents failed
        budget = final_state.get("budget", {})
        fraud = final_state.get("fraud", {})
        behavior = final_state.get("behavior", {})

        complete_data = {
            "session_id": session_id,
            "user_id": user_id,
            "steps": steps,
            "answer": final_state.get("final_answer"),
            # Primary structured output (from Explanation Agent)
            "structured_output": decision if decision else {
                "options": (final_state.get("processed_data") or {}).get("products", []),
                "best_choice": (final_state.get("processed_data") or {}).get("best_choice", ""),
                "budget": budget,
                "fraud": {
                    "risk_level": fraud.get("risk_level", "unknown"),
                    "reason": fraud.get("reason", ""),
                },
                "behavior": {
                    "spending_trend": behavior.get("spending_trend", "unknown"),
                    "anomalies": behavior.get("anomalies", []),
                    "insights": behavior.get("insights", []),
                },
                "personalized_explanation": final_state.get("final_answer", ""),
                "explanation": final_state.get("final_answer", ""),
            },
            "agent_errors": agent_errors,
            "agents_succeeded": [
                a for a in ("search", "budget", "fraud", "behavior", "explanation")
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
            "decision": final_state.get("decision"),
            "budget": final_state.get("budget"),
            "fraud": final_state.get("fraud"),
            "behavior": {
                "spending_trend": (final_state.get("behavior") or {}).get("spending_trend"),
                "anomaly_count": len((final_state.get("behavior") or {}).get("anomalies", [])),
            },
            "agent_errors": final_state.get("agent_errors", {}),
            "error": final_state.get("error"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await append_log(log_entry)
    except Exception as log_exc:
        logger.warning("[AgentService] Failed to persist log: %s", log_exc)

    return final_state
