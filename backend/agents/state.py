"""
agents/state.py

Phase 5 — Expanded AgentState for multi-agent orchestration with Behavior Intelligence.

All agents read from and write to this shared state object.
The orchestrator threads it through every LangGraph node.
"""

from __future__ import annotations

from typing import Any, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """
    Mutable shared state threaded through every node in the Phase 2 agent graph.

    Design principles:
    - Each agent owns its output key and never overwrites another agent's key.
    - All fields are optional so nodes can be skipped gracefully.
    - `logs` is an append-only audit trail for debugging.
    - `agent_errors` tracks per-agent failures so the system can continue.
    """

    # ── Input ──────────────────────────────────────────────────────────────
    query: str                    # raw user query
    session_id: str               # WebSocket session identifier
    user_id: str                  # which user to look up (default: u_001)

    # ── Orchestrator plan ──────────────────────────────────────────────────
    plan: Optional[str]           # JSON-encoded plan from planning step
    agents_to_run: list[str]      # which agents the orchestrator decided to run

    # ── Search Intelligence Agent output ──────────────────────────────────
    search_results: list[Any]     # raw SearchResult dicts
    processed_data: Optional[Any] # structured JSON from LLM analysis

    # ── Budget Agent output ────────────────────────────────────────────────
    budget: dict[str, Any]        # {can_afford, remaining_balance, ...}

    # ── Fraud Detection Agent output ───────────────────────────────────────
    fraud: dict[str, Any]         # {risk_level, score, flags, reason}

    # ── Compliance Agent output ────────────────────────────────────────────
    compliance: dict[str, Any]    # {is_compliant, policy_violations, ...}

    # ── Behavior Intelligence Agent output ─────────────────────────────────
    behavior: dict[str, Any]      # {spending_trend, anomalies, insights, proactive_alerts, ...}

    # ── Explanation Agent output ───────────────────────────────────────────
    decision: dict[str, Any]      # merged structured output per spec

    # ── Output ─────────────────────────────────────────────────────────────
    final_answer: Optional[str]
    error: Optional[str]

    # ── Meta ───────────────────────────────────────────────────────────────
    steps_taken: list[str]          # append-only execution trace
    retries: int
    logs: list[str]                 # human-readable audit log
    agent_errors: dict[str, str]    # agent_name → error message (for partial failures)
