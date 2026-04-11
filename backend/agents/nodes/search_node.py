"""
agents/nodes/search_node.py

Real Search Intelligence Agent Node — Phase 1.

Replaces dummy_node.py entirely. Every step executes real work:

  Planning   → LLM (Groq/Gemini) generates targeted search queries
  Searching  → Parallel Tavily execution (scraper fallback)
  Extraction → Deduplicate + rank raw search results
  Analysis   → LLM synthesises structured JSON answer
  Complete   → Return final AgentState

Every step streams events via StreamEmitter so the user sees the agent
reasoning in real-time.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from agents.state import AgentState
from core.config import settings
from core.constants import STEP_FINAL, STEP_PLANNING, STEP_PROCESSING, STEP_SEARCHING
from core.llm_router import llm_router
from core.logger import get_logger
from streaming.emitter import StreamEmitter
from tools.search.search_gateway import search_gateway
from tools.search.tavily import SearchResult

logger = get_logger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# PROMPTS
# ══════════════════════════════════════════════════════════════════════════════

_PLANNING_SYSTEM = """\
You are a financial research analyst AI. Your job is to decompose a user query \
into precise, targeted search queries that will be executed against real-time \
web search engines.

Rules:
- Generate 2 to 4 search queries.
- Each query must be specific, distinct, and optimised for web search.
- Queries must together cover: current data, analysis/opinions, and comparison.
- Output ONLY valid JSON — no prose, no markdown.

Output schema:
{
  "queries": ["query 1", "query 2", "query 3"],
  "reasoning": "Brief explanation of the search strategy"
}
"""

_ANALYSIS_SYSTEM = """\
You are a senior financial AI analyst. You are given a user's question and \
a set of real search results retrieved from the web. Your task is to analyse \
the results and produce a structured, accurate, and insightful response.

Rules:
- Base ALL claims strictly on the provided search results — do not hallucinate.
- If data is unavailable, say so explicitly.
- Be concise and factual.
- Output ONLY valid JSON — no prose, no markdown.

Output schema:
{
  "products": [
    {
      "name": "<instrument or finding name>",
      "price": "<price or metric if available, else 'N/A'>",
      "source": "<URL of the source>",
      "rating": "<analyst rating or sentiment: BUY/SELL/HOLD/NEUTRAL or score>"
    }
  ],
  "best_choice": "<top recommendation or key finding>",
  "reason": "<evidence-based justification drawn from search results>",
  "sentiment": "<bullish | bearish | neutral>",
  "confidence": <0.0 to 1.0>,
  "data_freshness": "<latest date found in results or 'unknown'>",
  "sources_used": ["<url1>", "<url2>"]
}
"""


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1: PLANNING
# ══════════════════════════════════════════════════════════════════════════════

async def _step_planning(query: str, emitter: StreamEmitter) -> dict[str, Any]:
    """
    Use the LLM to break the user query into targeted search queries.

    Returns:
        {"queries": [...], "reasoning": "..."}
    """
    await emitter.thinking(
        "Analysing your query and generating a targeted search strategy…",
        step=STEP_PLANNING,
    )

    messages = [
        {"role": "system", "content": _PLANNING_SYSTEM},
        {"role": "user", "content": f"User query: {query}"},
    ]

    result = await llm_router.complete(
        messages=messages,
        json_mode=True,
        temperature=0.1,
    )

    plan = result.as_json()
    queries: list[str] = plan.get("queries", [query])
    reasoning: str = plan.get("reasoning", "")

    await emitter.action(
        f"Search plan ready ({len(queries)} queries) via {result.provider.value.upper()}.",
        step=STEP_PLANNING,
        data={
            "provider": result.provider.value,
            "model": result.model,
            "queries": queries,
            "reasoning": reasoning,
        },
    )

    logger.info("[SearchNode] Plan generated: %d queries via %s", len(queries), result.provider)
    return plan


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2: SEARCHING
# ══════════════════════════════════════════════════════════════════════════════

async def _step_searching(
    queries: list[str],
    emitter: StreamEmitter,
) -> list[SearchResult]:
    """
    Execute all planned queries concurrently through the search gateway.
    Streams a status event per query result batch.

    Returns:
        Flat, deduplicated list of SearchResult objects.
    """
    await emitter.thinking(
        f"Executing {len(queries)} search queries in parallel…",
        step=STEP_SEARCHING,
    )

    # Parallel execution via the gateway (handles fallback per query)
    responses = await search_gateway.search_many(
        queries=queries,
        emitter=emitter,
        timeout=settings.SEARCH_TIMEOUT,
    )

    all_results: list[SearchResult] = []
    successful = 0

    for resp in responses:
        if resp.success:
            successful += 1
            await emitter.action(
                f"'{resp.query[:55]}…' → {len(resp.results)} results [{resp.results[0].source if resp.results else 'none'}]",
                step=STEP_SEARCHING,
                data=resp.to_dict(),
            )
            all_results.extend(resp.results)
        else:
            await emitter.error(
                f"Search failed for '{resp.query[:50]}': {resp.error}",
                step=STEP_SEARCHING,
            )

    logger.info(
        "[SearchNode] Search complete: %d/%d queries succeeded, %d raw results",
        successful, len(queries), len(all_results),
    )
    return all_results


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3: EXTRACTION / PROCESSING
# ══════════════════════════════════════════════════════════════════════════════

def _deduplicate(results: list[SearchResult]) -> list[SearchResult]:
    """Remove duplicate URLs, keep highest-scoring variant."""
    seen: dict[str, SearchResult] = {}
    for r in results:
        key = r.url.rstrip("/")
        if key not in seen or r.score > seen[key].score:
            seen[key] = r
    return sorted(seen.values(), key=lambda x: x.score, reverse=True)


async def _step_extraction(
    raw_results: list[SearchResult],
    emitter: StreamEmitter,
) -> list[SearchResult]:
    """
    Deduplicate, rank, and validate raw search results.

    Returns:
        Cleaned, ranked list of SearchResult objects.
    """
    await emitter.thinking(
        f"Processing {len(raw_results)} raw results — deduplicating and ranking…",
        step=STEP_PROCESSING,
    )

    cleaned = _deduplicate(raw_results)
    # Cap at top 10 to keep the LLM context concise
    top = cleaned[:10]

    await emitter.action(
        f"Extraction complete: {len(raw_results)} raw → {len(top)} unique, ranked results.",
        step=STEP_PROCESSING,
        data={
            "raw_count": len(raw_results),
            "unique_count": len(top),
            "top_sources": [r.source for r in top[:3]],
            "preview": [
                {"title": r.title, "url": r.url, "score": r.score}
                for r in top[:3]
            ],
        },
    )

    logger.info("[SearchNode] Extraction: %d → %d results", len(raw_results), len(top))
    return top


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4: LLM ANALYSIS → STRUCTURED OUTPUT
# ══════════════════════════════════════════════════════════════════════════════

def _format_results_for_llm(results: list[SearchResult]) -> str:
    """Render search results as a compact string for the LLM context window."""
    lines: list[str] = []
    for i, r in enumerate(results, 1):
        lines.append(
            f"[{i}] {r.title}\n"
            f"    URL: {r.url}\n"
            f"    Snippet: {r.snippet[:400]}"
        )
    return "\n\n".join(lines)


async def _step_analysis(
    query: str,
    results: list[SearchResult],
    emitter: StreamEmitter,
) -> dict[str, Any]:
    """
    Send the extracted results to the LLM for structured analysis.

    Returns:
        Structured JSON dict conforming to the output schema.
    """
    if not results:
        logger.warning("[SearchNode] No results to analyse — returning empty structure.")
        return {
            "products": [],
            "best_choice": "Insufficient data",
            "reason": "No search results were returned for this query.",
            "sentiment": "neutral",
            "confidence": 0.0,
            "data_freshness": "unknown",
            "sources_used": [],
        }

    await emitter.thinking(
        "Synthesising search results and generating structured financial analysis…",
        step=STEP_FINAL,
    )

    context = _format_results_for_llm(results)
    messages = [
        {"role": "system", "content": _ANALYSIS_SYSTEM},
        {
            "role": "user",
            "content": (
                f"User question: {query}\n\n"
                f"Search results:\n{context}"
            ),
        },
    ]

    llm_result = await llm_router.complete(
        messages=messages,
        json_mode=True,
        temperature=0.1,
    )

    structured = llm_result.as_json()

    # Ensure required keys always exist
    structured.setdefault("products", [])
    structured.setdefault("best_choice", "")
    structured.setdefault("reason", "")
    structured.setdefault("sentiment", "neutral")
    structured.setdefault("confidence", 0.0)
    structured.setdefault("data_freshness", "unknown")
    structured.setdefault("sources_used", [r.url for r in results[:5]])

    await emitter.result(
        structured.get("reason", "Analysis complete."),
        step=STEP_FINAL,
        data={
            "provider": llm_result.provider.value,
            "model": llm_result.model,
            "structured_output": structured,
        },
    )

    logger.info(
        "[SearchNode] Analysis complete via %s. Products=%d, Sentiment=%s",
        llm_result.provider, len(structured.get("products", [])), structured.get("sentiment"),
    )
    return structured


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC NODE ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def run_search_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Main entry point for the Search Intelligence Agent.

    Executes all 4 steps with real LLM + real search. Streams every step.
    Never crashes — errors are caught, reported, and gracefully handled.

    Args:
        state:   Current AgentState from the LangGraph pipeline.
        emitter: StreamEmitter bound to the active WebSocket session.

    Returns:
        Updated AgentState with all fields populated.
    """
    query = state.get("query", "")
    steps_taken: list[str] = state.get("steps_taken", [])
    error: str | None = None
    plan: dict | None = None
    structured_output: dict = {}

    logger.info("[SearchNode] Starting run | query='%s'", query[:80])

    try:
        # ── STEP 1: PLANNING ───────────────────────────────────────────────
        plan = await _step_planning(query, emitter)
        queries: list[str] = plan.get("queries", [query])
        steps_taken.append(STEP_PLANNING)

        # ── STEP 2: SEARCHING ──────────────────────────────────────────────
        raw_results = await _step_searching(queries, emitter)
        steps_taken.append(STEP_SEARCHING)

        # ── STEP 3: EXTRACTION ─────────────────────────────────────────────
        clean_results = await _step_extraction(raw_results, emitter)
        steps_taken.append(STEP_PROCESSING)

        # ── STEP 4: ANALYSIS ───────────────────────────────────────────────
        structured_output = await _step_analysis(query, clean_results, emitter)
        steps_taken.append(STEP_FINAL)

    except Exception as exc:  # noqa: BLE001
        error = str(exc)
        logger.exception("[SearchNode] Fatal error: %s", exc)
        await emitter.error(
            f"Agent encountered an error: {exc}",
            step="search_node",
            data={"exception": type(exc).__name__},
        )

    return {
        **state,
        "plan": json.dumps(plan) if plan else None,
        "search_results": [r.to_dict() for r in []] ,  # raw stored separately
        "processed_data": structured_output,
        "final_answer": structured_output.get("reason") or structured_output.get("best_choice"),
        "steps_taken": steps_taken,
        "error": error,
    }
