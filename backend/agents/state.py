"""
agents/state.py

Defines the AgentState TypedDict used by the LangGraph pipeline.
Keeping state in one place makes graph transitions explicit and testable.
"""

from __future__ import annotations

from typing import Any, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """
    Mutable bag of state threaded through every node in the agent graph.

    Fields are optional so individual nodes can add/mutate them without
    requiring every node to initialise every key.
    """

    # ── Input ──────────────────────────────────────────────────────────────
    query: str                    # raw user query
    session_id: str               # WebSocket session identifier

    # ── Intermediate ───────────────────────────────────────────────────────
    plan: Optional[str]           # planning node output
    search_results: list[Any]     # search node output
    processed_data: Optional[Any] # processing node output

    # ── Output ─────────────────────────────────────────────────────────────
    final_answer: Optional[str]
    error: Optional[str]

    # ── Meta ───────────────────────────────────────────────────────────────
    steps_taken: list[str]        # append-only execution trace
    retries: int
