"""
agents/nodes/dummy_node.py

Phase 0 dummy agent node.

Simulates realistic multi-step AI reasoning with streamed events.
Designed to be swapped out for a real LLM node without changing the
orchestrator or service layer.

Each step:
  1. Emits a "thinking" event (what the AI is about to do)
  2. Simulates async work (asyncio.sleep)
  3. Emits an "action" or "result" event with output

Step sequence:
  planning → searching → processing → final
"""

from __future__ import annotations

import asyncio
import random
from typing import Any

from agents.state import AgentState
from core.config import settings
from core.constants import STEP_FINAL, STEP_PLANNING, STEP_PROCESSING, STEP_SEARCHING
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)

# ── Simulated reasoning corpus ─────────────────────────────────────────────

_PLANNING_THOUGHTS = [
    "Breaking down your query into sub-questions…",
    "Identifying key financial entities and time ranges…",
    "Mapping intent: {query_preview} → analysis pipeline",
    "Determining required data sources and tool chain…",
]

_SEARCH_THOUGHTS = [
    "Scanning market data feeds for relevant signals…",
    "Querying indexed financial documents…",
    "Cross-referencing ticker symbols and macroeconomic indicators…",
    "Aggregating results from multiple data shards…",
]

_PROCESSING_THOUGHTS = [
    "Normalising raw search results into structured schema…",
    "Running statistical relevance filter (threshold: 0.72)…",
    "Applying entity resolution and deduplication…",
    "Synthesising insights from {n} data points…",
]

_FINAL_THOUGHTS = [
    "Composing final response with evidence citations…",
    "Validating answer against retrieved context…",
    "Formatting output for frontend consumption…",
]


def _pick(pool: list[str], **fmt) -> str:
    tpl = random.choice(pool)
    return tpl.format(**fmt) if fmt else tpl


# ── Node implementation ────────────────────────────────────────────────────

async def run_dummy_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Execute the full dummy reasoning pipeline, streaming events at each step.

    Args:
        state:   Current agent state (mutated and returned).
        emitter: StreamEmitter bound to the active WebSocket session.

    Returns:
        Updated AgentState with plan, search_results, processed_data, final_answer.
    """
    query = state.get("query", "")
    delay = settings.AGENT_STEP_DELAY
    steps_taken: list[str] = state.get("steps_taken", [])

    logger.info("[DummyNode] Starting run for query='%s'", query)

    # ── Step 1: Planning ───────────────────────────────────────────────────
    await emitter.thinking(
        _pick(_PLANNING_THOUGHTS, query_preview=query[:40]),
        step=STEP_PLANNING,
    )
    await asyncio.sleep(delay)

    plan = _generate_plan(query)
    await emitter.action(
        f"Plan ready: {plan}",
        step=STEP_PLANNING,
        data={"plan": plan},
    )
    await asyncio.sleep(delay * 0.5)
    steps_taken.append(STEP_PLANNING)

    # ── Step 2: Searching ──────────────────────────────────────────────────
    await emitter.thinking(
        _pick(_SEARCH_THOUGHTS),
        step=STEP_SEARCHING,
    )
    await asyncio.sleep(delay * 1.2)

    search_results = _simulate_search(query)
    await emitter.action(
        f"Retrieved {len(search_results)} relevant records.",
        step=STEP_SEARCHING,
        data={"count": len(search_results), "preview": search_results[:2]},
    )
    await asyncio.sleep(delay * 0.5)
    steps_taken.append(STEP_SEARCHING)

    # ── Step 3: Processing ─────────────────────────────────────────────────
    await emitter.thinking(
        _pick(_PROCESSING_THOUGHTS, n=len(search_results)),
        step=STEP_PROCESSING,
    )
    await asyncio.sleep(delay * 1.5)

    processed = _process_results(search_results)
    await emitter.action(
        "Processing complete. Key signals extracted.",
        step=STEP_PROCESSING,
        data={"signals": processed},
    )
    await asyncio.sleep(delay * 0.5)
    steps_taken.append(STEP_PROCESSING)

    # ── Step 4: Final Answer ───────────────────────────────────────────────
    await emitter.thinking(
        _pick(_FINAL_THOUGHTS),
        step=STEP_FINAL,
    )
    await asyncio.sleep(delay)

    final_answer = _compose_answer(query, processed)
    await emitter.result(
        final_answer,
        step=STEP_FINAL,
        data={
            "answer": final_answer,
            "sources": [r["source"] for r in search_results],
            "confidence": round(random.uniform(0.78, 0.97), 2),
        },
    )
    steps_taken.append(STEP_FINAL)

    logger.info("[DummyNode] Run complete. Steps: %s", steps_taken)

    return {
        **state,
        "plan": plan,
        "search_results": search_results,
        "processed_data": processed,
        "final_answer": final_answer,
        "steps_taken": steps_taken,
        "error": None,
    }


# ── Internal simulators ────────────────────────────────────────────────────

def _generate_plan(query: str) -> str:
    topics = ["portfolio risk", "market trends", "asset allocation", "earnings analysis"]
    focus = next((t for t in topics if any(w in query.lower() for w in t.split())), "financial analysis")
    return f"1) Retrieve {focus} data  2) Identify key signals  3) Synthesise insights"


def _simulate_search(query: str) -> list[dict[str, Any]]:
    sources = ["Bloomberg Feed", "SEC EDGAR", "Reuters API", "Internal Ledger", "Tavily Search"]
    return [
        {
            "source": random.choice(sources),
            "title": f"Financial record #{i + 1} related to '{query[:20]}…'",
            "relevance": round(random.uniform(0.6, 1.0), 2),
            "snippet": f"Simulated content excerpt {i + 1} with financial context.",
        }
        for i in range(random.randint(3, 7))
    ]


def _process_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    avg_relevance = round(sum(r["relevance"] for r in results) / len(results), 2)
    return {
        "record_count": len(results),
        "avg_relevance": avg_relevance,
        "top_sources": list({r["source"] for r in results}),
        "sentiment": random.choice(["bullish", "bearish", "neutral"]),
    }


def _compose_answer(query: str, processed: dict[str, Any]) -> str:
    return (
        f"Based on analysis of {processed['record_count']} financial records "
        f"(avg. relevance: {processed['avg_relevance']}), the overall market "
        f"sentiment for your query '{query[:60]}' appears **{processed['sentiment']}**. "
        f"Top contributing sources: {', '.join(processed['top_sources'][:3])}."
    )
