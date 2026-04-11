"""
agents/orchestrator.py

LangGraph-ready orchestrator for the FinVerse AI agent pipeline.

Phase 0: Runs a linear graph (planning → searching → processing → final).
Phase 1+: Add conditional edges, tool calls, human-in-the-loop nodes.

The orchestrator is compiled once at module load and reused across requests,
following LangGraph's recommended pattern.
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from agents.nodes.dummy_node import run_dummy_node
from agents.state import AgentState
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)


# ── Node wrappers ─────────────────────────────────────────────────────────
# LangGraph nodes receive *only* state. We close over the emitter via a
# factory pattern so the orchestrator stays pure w.r.t. the graph API.

def _build_graph(emitter: StreamEmitter) -> StateGraph:
    """
    Build a fresh StateGraph for a single agent run.

    Each call creates a new compiled graph because the emitter is
    request-scoped (tied to a WebSocket session).
    """
    builder = StateGraph(AgentState)

    # ── Nodes ──────────────────────────────────────────────────────────────
    async def dummy_node(state: AgentState) -> AgentState:
        return await run_dummy_node(state, emitter)

    builder.add_node("dummy_agent", dummy_node)

    # ── Edges ──────────────────────────────────────────────────────────────
    builder.set_entry_point("dummy_agent")
    builder.add_edge("dummy_agent", END)

    return builder.compile()


# ── Public API ─────────────────────────────────────────────────────────────

async def run_agent(
    query: str,
    emitter: StreamEmitter,
    session_id: str | None = None,
) -> AgentState:
    """
    Compile and invoke the agent graph for a single query.

    Args:
        query:      The user's natural-language query.
        emitter:    StreamEmitter bound to the active WebSocket.
        session_id: Optional session identifier for tracing.

    Returns:
        Final AgentState after all nodes have executed.
    """
    logger.info("[Orchestrator] Invoking agent for session=%s query='%s'", session_id, query[:80])

    initial_state: AgentState = {
        "query": query,
        "session_id": session_id or "",
        "plan": None,
        "search_results": [],
        "processed_data": None,
        "final_answer": None,
        "error": None,
        "steps_taken": [],
        "retries": 0,
    }

    try:
        graph = _build_graph(emitter)
        final_state: Any = await graph.ainvoke(initial_state)
        logger.info("[Orchestrator] Agent completed. Steps: %s", final_state.get("steps_taken"))
        return final_state
    except Exception as exc:  # noqa: BLE001
        logger.exception("[Orchestrator] Agent run failed: %s", exc)
        await emitter.error(f"Agent pipeline failed: {exc}", step="orchestrator")
        return {**initial_state, "error": str(exc)}
