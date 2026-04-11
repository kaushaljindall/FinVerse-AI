"""
agents/nodes/search_node.py

Real Hybrid Search Intelligence Agent Node (Tavily vs PinchTab)

Decides between simple web search vs deep browser interaction and extracts
product details fully matching the final output schema.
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
from tools.fallback import execute_browser_with_fallback

logger = get_logger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# PROMPTS
# ══════════════════════════════════════════════════════════════════════════════

_PLANNING_SYSTEM = """\
You are a financial research analyst AI. Your job is to classify the user's \
intent to determine the optimal search approach.

Rules:
- If query requires tracking dynamic content, multiple product price/rating comparisons, \
deep DOM extraction, evaluate it as "browser".
- If query is a simple factual question or general info, evaluate it as "tavily".
- Then, generate 2 precise search queries.
- Output ONLY valid JSON.

Output schema:
{
  "strategy": "browser" | "tavily",
  "queries": ["query 1", "query 2"],
  "reasoning": "Brief explanation of the search strategy"
}
"""

_ANALYSIS_SYSTEM = """\
You are a senior financial AI analyst. You are given a user's question and \
extracted data retrieved via web automation. Your task is to analyse \
the results and produce a structured response.

Rules:
- Output exact values found. If unknown, put 'N/A'.
- Maintain the exact keys required.
- Output ONLY valid JSON — no prose, no markdown.

Output schema:
{
  "options": [
    {
      "name": "<instrument or finding name>",
      "price": "<price string if available, else 'N/A'>",
      "source": "<URL or source tag>",
      "rating": "<BUY/SELL/HOLD/NEUTRAL or analyst rating>"
    }
  ],
  "best_choice": "<top recommendation or key finding in one sentence>",
  "reason": "<evidence-based justification drawn from search results>",
  "method_used": "<method passed from context>"
}
"""


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1: PLANNING
# ══════════════════════════════════════════════════════════════════════════════

async def _step_planning(query: str, emitter: StreamEmitter) -> dict[str, Any]:
    await emitter.thinking("🧠 Analysing intent to pick Tavily or Browser...", step=STEP_PLANNING)
    messages = [
        {"role": "system", "content": _PLANNING_SYSTEM},
        {"role": "user", "content": f"User query: {query}"},
    ]
    result = await llm_router.complete(messages=messages, json_mode=True, temperature=0.1)
    plan = result.as_json()
    
    strategy = plan.get("strategy", "tavily")
    await emitter.action(
        f"Search Strategy: {strategy.upper()} ({plan.get('reasoning')})",
        step=STEP_PLANNING,
        data={"strategy": strategy, "queries": plan.get("queries")}
    )
    return plan


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2: HYBRID SEARCH
# ══════════════════════════════════════════════════════════════════════════════

async def _step_hybrid_search(
    query: str,
    plan: dict,
    emitter: StreamEmitter,
) -> tuple[str, str]:
    """ returns (content_text, method_used) """
    strategy = plan.get("strategy", "tavily")
    queries = plan.get("queries", [query])
    
    if strategy == "browser":
        # Launch Browser Hybrid Fallback Loop
        text_content, actual_method = await execute_browser_with_fallback(queries[0], emitter)
        if actual_method != "tavily":
            return text_content, actual_method
        # Cascade back to Tavily if browser layer failed
        await emitter.action("⚠️ Fallback to Tavily API...", step=STEP_SEARCHING)

    # Standard Tavily
    await emitter.thinking(f"Executing Tavily search for {len(queries)} queries...", step=STEP_SEARCHING)
    responses = await search_gateway.search_many(queries=queries, emitter=emitter, timeout=settings.SEARCH_TIMEOUT)
    raw_text = []
    for resp in responses:
        if resp.success:
            for r in resp.results:
                raw_text.append(f"Title: {r.title}\nURL: {r.url}\nContent: {r.snippet}")
    return "\n\n".join(raw_text), "tavily"


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3: LLM ANALYSIS → STRUCTURED OUTPUT
# ══════════════════════════════════════════════════════════════════════════════

async def _step_analysis(query: str, context: str, method_used: str, emitter: StreamEmitter) -> dict[str, Any]:
    if not context.strip():
        return {
            "options": [],
            "best_choice": "Insufficient data",
            "reason": "No search results returned.",
            "method_used": method_used
        }

    await emitter.thinking("📄 Synthesising extracted web data...", step=STEP_PROCESSING)
    messages = [
        {"role": "system", "content": _ANALYSIS_SYSTEM},
        {"role": "user", "content": f"User query: {query}\n\nData Context:\n{context[:20000]}\n\nMethod used to retrieve: {method_used}"},
    ]
    llm_result = await llm_router.complete(messages=messages, json_mode=True, temperature=0.1)
    structured = llm_result.as_json()

    # Ensure required keys
    structured.setdefault("options", [])
    structured.setdefault("best_choice", "")
    structured.setdefault("reason", "")
    structured["method_used"] = method_used

    await emitter.result(
        f"Search complete via {method_used.upper()}.",
        step=STEP_FINAL,
    )
    return structured


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC NODE ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def run_search_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    query = state.get("query", "")
    steps_taken: list[str] = state.get("steps_taken", [])
    error: str | None = None
    plan: dict | None = None
    structured_output: dict = {}

    try:
        plan = await _step_planning(query, emitter)
        steps_taken.append(STEP_PLANNING)

        extracted_text, method_used = await _step_hybrid_search(query, plan, emitter)
        steps_taken.append(STEP_SEARCHING)

        structured_output = await _step_analysis(query, extracted_text, method_used, emitter)
        steps_taken.append(STEP_FINAL)

    except Exception as exc:  # noqa: BLE001
        error = str(exc)
        logger.exception("[SearchNode] Fatal error: %s", exc)
        await emitter.error(f"Search agent error: {exc}", step="search_node")

    return {
        **state,
        "plan": json.dumps(plan) if plan else None,
        "processed_data": structured_output,
        "final_answer": structured_output.get("best_choice"),
        "steps_taken": steps_taken,
        "error": error,
    }
