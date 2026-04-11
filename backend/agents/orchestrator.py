"""
agents/orchestrator.py

Phase 2 — Full LangGraph multi-agent orchestrator.

Graph topology:
  [orchestrate] → [parallel_agents] → [explanation] → END

Where [parallel_agents] runs:
  - Search Intelligence Agent   ──┐
  - Budget Agent                ──┼── asyncio.gather (true parallel, 5s timeout each)
  - Fraud Detection Agent       ──┘

Design decisions:
- A fresh graph is compiled per request (session-scoped StreamEmitter).
- Each phase is a discrete LangGraph node with a clear responsibility.
- Parallel execution uses asyncio.gather with per-agent timeouts.
- Agent failures are caught individually; system continues with partial data.
- No hardcoded execution order — orchestrate_node uses LLM to decide which agents to activate.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from langgraph.graph import END, StateGraph

from agents.nodes.budget_node import run_budget_node
from agents.nodes.explanation_node import run_explanation_node
from agents.nodes.fraud_node import run_fraud_node
from agents.nodes.search_node import run_search_node
from agents.state import AgentState
from core.constants import STEP_ORCHESTRATING
from core.llm_router import llm_router
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)

# ── Per-agent timeout (seconds) ───────────────────────────────────────────
AGENT_TIMEOUT = 15.0

# ── Orchestrator planning prompt ──────────────────────────────────────────
_ORCHESTRATOR_SYSTEM = """\
You are the orchestration controller for FinVerse AI. Given a user query, \
decide which specialist agents are relevant to run.

Available agents:
- "search": Search Intelligence Agent — searches the web for products, prices, news
- "budget": Budget Agent — analyses user's financial profile and affordability
- "fraud": Fraud Detection Agent — checks for suspicious transaction patterns

Rules:
- Always include "search" if the query involves products, prices, or investment decisions.
- Always include "budget" if the user might be spending money (buying, investing, subscribing).
- Always include "fraud" if the user is considering a financial transaction.
- For pure informational queries (definitions, news), only run "search".
- Output ONLY valid JSON.

Output schema:
{
  "agents": ["search", "budget", "fraud"],
  "reasoning": "Brief explanation of why these agents were selected"
}
"""


# ══════════════════════════════════════════════════════════════════════════
# NODE 1: ORCHESTRATE — Decide which agents to run
# ══════════════════════════════════════════════════════════════════════════

async def _orchestrate_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Orchestration planning node.

    Uses the LLM to decide which agents are relevant for the query.
    Falls back to running all agents if the LLM fails.
    """
    query = state.get("query", "")
    steps_taken: list[str] = list(state.get("steps_taken", []))

    await emitter.thinking(
        "🧠 Orchestrator: Analysing query and deciding which agents to activate…",
        step=STEP_ORCHESTRATING,
    )

    agents_to_run: list[str] = ["search", "budget", "fraud"]  # default: all
    plan_reasoning = "Running all agents by default."

    try:
        messages = [
            {"role": "system", "content": _ORCHESTRATOR_SYSTEM},
            {"role": "user", "content": f"User query: {query}"},
        ]
        result = await asyncio.wait_for(
            llm_router.complete(messages=messages, json_mode=True, temperature=0.0),
            timeout=8.0,
        )
        plan = result.as_json()
        agents_to_run = plan.get("agents", ["search", "budget", "fraud"])
        plan_reasoning = plan.get("reasoning", "")
        logger.info("[Orchestrator] Plan decided: %s | %s", agents_to_run, plan_reasoning)

    except Exception as exc:
        logger.warning("[Orchestrator] Planning LLM failed (%s) — running all agents.", exc)

    agent_icons = {"search": "🔎", "budget": "💰", "fraud": "🚨"}
    agent_names = [f"{agent_icons.get(a, '⚡')} {a.capitalize()} Agent" for a in agents_to_run]

    await emitter.action(
        f"Activating {len(agents_to_run)} agent(s): {', '.join(agent_names)}",
        step=STEP_ORCHESTRATING,
        data={
            "agents_to_run": agents_to_run,
            "reasoning": plan_reasoning,
        },
    )

    steps_taken.append(STEP_ORCHESTRATING)

    return {
        **state,
        "agents_to_run": agents_to_run,
        "plan": json.dumps({"agents": agents_to_run, "reasoning": plan_reasoning}),
        "steps_taken": steps_taken,
        "agent_errors": state.get("agent_errors", {}),
        "logs": state.get("logs", []) + [f"Orchestrator activated: {agents_to_run}"],
    }


# ══════════════════════════════════════════════════════════════════════════
# NODE 2: PARALLEL AGENTS — Run search + budget + fraud concurrently
# ══════════════════════════════════════════════════════════════════════════

async def _run_single_agent_safe(
    name: str,
    coro,
    state: AgentState,
    emitter: StreamEmitter,
    timeout: float = AGENT_TIMEOUT,
) -> AgentState:
    """
    Run a single agent coroutine with timeout and error containment.
    Returns partial state update on failure — never raises.
    """
    try:
        return await asyncio.wait_for(coro(state, emitter), timeout=timeout)
    except asyncio.TimeoutError:
        msg = f"{name} agent timed out after {timeout}s"
        logger.error("[Orchestrator] %s", msg)
        await emitter.error(msg, step=name)
        return {
            **state,
            "agent_errors": {**state.get("agent_errors", {}), name: f"Timeout after {timeout}s"},
        }
    except Exception as exc:
        msg = f"{name} agent failed: {exc}"
        logger.exception("[Orchestrator] %s", msg)
        await emitter.error(msg, step=name)
        return {
            **state,
            "agent_errors": {**state.get("agent_errors", {}), name: str(exc)},
        }


def _deep_merge_states(base: AgentState, *updates: AgentState) -> AgentState:
    """
    Merge multiple partial AgentState updates into one.

    Strategy:
    - Each agent output key (search_results, budget_status, fraud_score,
      processed_data) takes the non-None value from the corresponding update.
    - steps_taken and logs are unioned.
    - agent_errors are merged (last-write wins per key).
    """
    result: dict[str, Any] = dict(base)

    all_steps: list[str] = list(base.get("steps_taken", []))
    all_logs: list[str] = list(base.get("logs", []))
    all_errors: dict[str, str] = dict(base.get("agent_errors", {}))

    for update in updates:
        # Merge scalar agent outputs (non-None wins)
        for key in ("processed_data", "search_results", "budget_status", "fraud_score"):
            val = update.get(key)
            if val is not None and val != {} and val != []:
                result[key] = val

        # Union step lists
        for step in update.get("steps_taken", []):
            if step not in all_steps:
                all_steps.append(step)

        # Union log lists
        all_logs.extend(update.get("logs", []))

        # Merge errors
        all_errors.update(update.get("agent_errors", {}))

    result["steps_taken"] = all_steps
    result["logs"] = all_logs
    result["agent_errors"] = all_errors
    return result  # type: ignore[return-value]


async def _parallel_agents_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Parallel agent execution node.

    Runs search, budget, and fraud agents concurrently using asyncio.gather.
    Each agent has an independent timeout and error boundary.
    Merges all partial state updates into a single combined state.
    """
    agents_to_run: list[str] = state.get("agents_to_run", ["search", "budget", "fraud"])

    await emitter.thinking(
        f"⚡ Launching {len(agents_to_run)} agent(s) in parallel…",
        step="parallel",
    )

    # Build coroutine tasks for each requested agent
    _runner_map = {
        "search": run_search_node,
        "budget": run_budget_node,
        "fraud":  run_fraud_node,
    }

    tasks: list[asyncio.Task] = []
    task_names: list[str] = []

    for agent_name in agents_to_run:
        runner = _runner_map.get(agent_name)
        if runner is None:
            logger.warning("[Orchestrator] Unknown agent '%s' — skipping.", agent_name)
            continue
        task = asyncio.create_task(
            _run_single_agent_safe(agent_name, runner, state, emitter),
            name=f"agent_{agent_name}",
        )
        tasks.append(task)
        task_names.append(agent_name)

    # Run all agents concurrently — gather never raises (errors caught inside)
    results: list[AgentState] = await asyncio.gather(*tasks, return_exceptions=False)

    # Merge all partial states into one
    merged = _deep_merge_states(state, *results)

    succeeded = [
        name for name, r in zip(task_names, results)
        if name not in merged.get("agent_errors", {})
    ]
    failed = [
        name for name, r in zip(task_names, results)
        if name in merged.get("agent_errors", {})
    ]

    await emitter.action(
        f"Parallel execution complete: {len(succeeded)}/{len(tasks)} agents succeeded"
        + (f" | Failed: {', '.join(failed)}" if failed else ""),
        step="parallel",
        data={"succeeded": succeeded, "failed": failed},
    )

    logger.info(
        "[Orchestrator] Parallel phase done | succeeded=%s | failed=%s",
        succeeded, failed,
    )
    return merged


# ══════════════════════════════════════════════════════════════════════════
# NODE 3: EXPLANATION — Synthesise and produce final output
# ══════════════════════════════════════════════════════════════════════════

async def _explanation_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """Thin wrapper that calls the Explanation Agent node."""
    return await run_explanation_node(state, emitter)


# ══════════════════════════════════════════════════════════════════════════
# GRAPH BUILDER
# ══════════════════════════════════════════════════════════════════════════

def _build_graph(emitter: StreamEmitter) -> Any:
    """
    Compile the Phase 2 LangGraph.

    The emitter is closed over by each node so agents stream events
    without holding a direct reference to the WebSocket.
    """
    builder = StateGraph(AgentState)

    # ── Wrap nodes with emitter closure ────────────────────────────────────
    async def node_orchestrate(state: AgentState) -> AgentState:
        return await _orchestrate_node(state, emitter)

    async def node_parallel_agents(state: AgentState) -> AgentState:
        return await _parallel_agents_node(state, emitter)

    async def node_explanation(state: AgentState) -> AgentState:
        return await _explanation_node(state, emitter)

    # ── Register nodes ──────────────────────────────────────────────────────
    builder.add_node("orchestrate", node_orchestrate)
    builder.add_node("parallel_agents", node_parallel_agents)
    builder.add_node("explanation", node_explanation)

    # ── Wire edges (linear — execution order enforced) ─────────────────────
    builder.set_entry_point("orchestrate")
    builder.add_edge("orchestrate", "parallel_agents")
    builder.add_edge("parallel_agents", "explanation")
    builder.add_edge("explanation", END)

    return builder.compile()


# ══════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ══════════════════════════════════════════════════════════════════════════

async def run_agent(
    query: str,
    emitter: StreamEmitter,
    session_id: str | None = None,
    user_id: str = "u_001",
) -> AgentState:
    """
    Compile and invoke the Phase 2 multi-agent graph for a single query.

    Args:
        query:      The user's natural-language query.
        emitter:    StreamEmitter bound to the active WebSocket.
        session_id: Optional session identifier for tracing.
        user_id:    Which user's financial data to load (default: u_001).

    Returns:
        Final AgentState with all agent outputs populated.
    """
    logger.info(
        "[Orchestrator] ▶ Starting multi-agent run | session=%s | user=%s | query='%s'",
        session_id, user_id, query[:80],
    )

    initial_state: AgentState = {
        "query": query,
        "session_id": session_id or "",
        "user_id": user_id,
        # Search
        "plan": None,
        "agents_to_run": [],
        "search_results": [],
        "processed_data": None,
        # Budget
        "budget_status": {},
        # Fraud
        "fraud_score": {},
        # Explanation
        "final_decision": {},
        # Output
        "final_answer": None,
        "error": None,
        # Meta
        "steps_taken": [],
        "retries": 0,
        "logs": [],
        "agent_errors": {},
    }

    try:
        graph = _build_graph(emitter)
        final_state: AgentState = await graph.ainvoke(initial_state)

        logger.info(
            "[Orchestrator] ✅ Run complete | steps=%s | errors=%s",
            final_state.get("steps_taken"),
            final_state.get("agent_errors"),
        )
        return final_state

    except Exception as exc:  # noqa: BLE001
        logger.exception("[Orchestrator] Fatal pipeline error: %s", exc)
        await emitter.error(f"Agent pipeline failed: {exc}", step="orchestrator")
        return {
            **initial_state,
            "error": str(exc),
            "final_decision": {},
        }
