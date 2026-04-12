"""
execution/runner.py

Phase 2 — Entry point for agent graph execution.
Compiles the LangGraph orchestrator and runs the full multi-agent flow.
"""

from __future__ import annotations

from typing import Any

from agents.orchestrator import _build_graph
from agents.state import AgentState
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)


async def run_pipeline(
    query: str,
    emitter: StreamEmitter,
    session_id: str | None = None,
    user_id: str = "u_001",
) -> AgentState:
    """
    Compile and invoke the multi-agent graph run for a single query.
    """
    logger.info(
        "[ExecutionRunner] ▶ Starting multi-agent run | session=%s | user=%s | query='%s'",
        session_id, user_id, query[:80],
    )

    initial_state: AgentState = {
        "query": query,
        "session_id": session_id or "",
        "user_id": user_id,
        "plan": None,
        "agents_to_run": [],
        "search_results": [],
        "processed_data": None,
        "budget": {},
        "fraud": {},
        "compliance": {},
        "behavior": {},
        "decision": {},
        "final_answer": None,
        "error": None,
        "steps_taken": [],
        "retries": 0,
        "logs": [],
        "agent_errors": {},
    }

    try:
        graph = _build_graph(emitter)
        final_state: AgentState = await graph.ainvoke(initial_state)

        logger.info(
            "[ExecutionRunner] ✅ Run complete | steps=%s | errors=%s",
            final_state.get("steps_taken"),
            final_state.get("agent_errors"),
        )
        return final_state

    except Exception as exc:  # noqa: BLE001
        logger.exception("[ExecutionRunner] Fatal pipeline error: %s", exc)
        await emitter.error(f"Agent pipeline failed: {exc}", step="orchestrator")
        initial_state["error"] = str(exc)
        return initial_state
