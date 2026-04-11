"""
agents/nodes/explanation_node.py

Explanation Agent — Phase 2.

Responsibilities:
  1. Collect outputs from all previous agents (search, budget, fraud).
  2. Identify any missing/failed agent data and note it explicitly.
  3. Call the LLM to synthesise a clear, human-readable combined explanation.
  4. Assemble the final_decision dict conforming to the strict output spec.
  5. Stream a rich summary event.

This is always the last node before END.
"""

from __future__ import annotations

import json
from typing import Any

from agents.state import AgentState
from core.constants import STEP_EXPLANATION, STEP_FINAL
from core.llm_router import llm_router
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)

# ── System prompt ──────────────────────────────────────────────────────────

_EXPLANATION_SYSTEM = """\
You are FinVerse AI's senior financial analyst. You have received data from three \
specialist agents — Search Intelligence, Budget Analysis, and Fraud Detection — \
and must synthesise them into a clear, actionable final recommendation.

Rules:
- Be concise, precise, and grounded in the data provided.
- Do NOT invent facts not present in the data.
- If an agent's data is missing, explicitly say so.
- Use plain language a non-technical user can understand.
- Highlight the most important finding first.
- Output ONLY valid JSON — no prose, no markdown fences.

Output schema (strictly follow this):
{
  "product_options": [
    {
      "name": "<product/investment name>",
      "price": "<price string or N/A>",
      "source": "<URL>",
      "rating": "<BUY/SELL/HOLD/NEUTRAL or analyst rating>"
    }
  ],
  "best_choice": "<top recommendation or key finding in one sentence>",
  "budget_status": {
    "can_afford": <true|false>,
    "remaining_balance": <number in INR>,
    "recommendation": "<SAFE|CAUTION|NOT RECOMMENDED>",
    "recommendation_reason": "<one sentence>"
  },
  "fraud_risk": {
    "risk_level": "<low|medium|high|unknown>",
    "risk_score": <0-100>,
    "reason": "<one to two sentences>"
  },
  "explanation": "<2-4 sentence combined narrative for the user>",
  "data_quality": {
    "agents_succeeded": [<list of agent names that returned data>],
    "agents_failed": [<list of agent names that failed>],
    "confidence": <0.0 to 1.0>
  }
}
"""


# ── Context builder ─────────────────────────────────────────────────────────

def _build_context(state: AgentState) -> str:
    """Render all agent outputs into a compact LLM context string."""
    sections: list[str] = []

    # Search results
    processed_data = state.get("processed_data")
    if processed_data:
        sections.append(
            "[SEARCH AGENT OUTPUT]\n"
            + json.dumps(processed_data, indent=2, default=str)
        )
    else:
        sections.append("[SEARCH AGENT OUTPUT]\nNot available or failed.")

    # Budget status
    budget_status = state.get("budget_status")
    if budget_status and "error" not in budget_status:
        sections.append(
            "[BUDGET AGENT OUTPUT]\n"
            + json.dumps(budget_status, indent=2, default=str)
        )
    else:
        err = budget_status.get("error", "unknown") if budget_status else "not run"
        sections.append(f"[BUDGET AGENT OUTPUT]\nFailed: {err}")

    # Fraud score
    fraud_score = state.get("fraud_score")
    if fraud_score and "error" not in fraud_score:
        sections.append(
            "[FRAUD AGENT OUTPUT]\n"
            + json.dumps(fraud_score, indent=2, default=str)
        )
    else:
        err = fraud_score.get("error", "unknown") if fraud_score else "not run"
        sections.append(f"[FRAUD AGENT OUTPUT]\nFailed: {err}")

    # Agent errors
    agent_errors = state.get("agent_errors", {})
    if agent_errors:
        sections.append(
            "[AGENT ERRORS]\n"
            + json.dumps(agent_errors, indent=2)
        )

    return "\n\n".join(sections)


def _identify_agent_status(state: AgentState) -> tuple[list[str], list[str]]:
    """Return (succeeded, failed) agent lists based on state content."""
    succeeded: list[str] = []
    failed: list[str] = []
    agent_errors = state.get("agent_errors", {})

    if state.get("processed_data"):
        succeeded.append("search")
    else:
        failed.append("search")

    bs = state.get("budget_status", {})
    if bs and "error" not in bs:
        succeeded.append("budget")
    else:
        failed.append("budget")

    fs = state.get("fraud_score", {})
    if fs and "error" not in fs:
        succeeded.append("fraud")
    else:
        failed.append("fraud")

    return succeeded, failed


# ── Fallback final_decision (when LLM call fails) ──────────────────────────

def _fallback_decision(state: AgentState, succeeded: list[str], failed: list[str]) -> dict[str, Any]:
    """Assemble a best-effort final_decision from raw state without LLM."""
    processed = state.get("processed_data") or {}
    budget = state.get("budget_status") or {}
    fraud = state.get("fraud_score") or {}

    products = processed.get("products", [])
    return {
        "product_options": products,
        "best_choice": processed.get("best_choice", "Insufficient data — see individual agent results."),
        "budget_status": {
            "can_afford": budget.get("can_afford", False),
            "remaining_balance": budget.get("remaining_balance", 0),
            "recommendation": budget.get("recommendation", "UNKNOWN"),
            "recommendation_reason": budget.get("recommendation_reason", "Budget data unavailable."),
        },
        "fraud_risk": {
            "risk_level": fraud.get("risk_level", "unknown"),
            "risk_score": fraud.get("risk_score", -1),
            "reason": fraud.get("reason", "Fraud data unavailable."),
        },
        "explanation": (
            f"Analysis completed with partial data. "
            f"Agents succeeded: {', '.join(succeeded) or 'none'}. "
            f"Agents failed: {', '.join(failed) or 'none'}. "
            "Please review individual agent outputs above."
        ),
        "data_quality": {
            "agents_succeeded": succeeded,
            "agents_failed": failed,
            "confidence": round(len(succeeded) / 3, 2),
        },
    }


# ── Public node entry point ─────────────────────────────────────────────────

async def run_explanation_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Explanation Agent — always runs last.

    Synthesises all agent outputs into the final structured decision
    using LLM reasoning. Falls back gracefully if LLM fails.
    """
    query = state.get("query", "")
    steps_taken: list[str] = list(state.get("steps_taken", []))
    agent_errors: dict[str, str] = dict(state.get("agent_errors", {}))

    logger.info("[ExplanationNode] Starting | query='%s'", query[:60])

    succeeded, failed = _identify_agent_status(state)

    await emitter.thinking(
        f"🧠 Explanation Agent: Synthesising outputs from {len(succeeded)} agent(s) "
        f"({', '.join(succeeded)}) into final decision…",
        step=STEP_EXPLANATION,
    )

    if failed:
        await emitter.action(
            f"⚠️ {len(failed)} agent(s) had issues ({', '.join(failed)}) — "
            "explanation will note missing data.",
            step=STEP_EXPLANATION,
        )

    context = _build_context(state)
    messages = [
        {"role": "system", "content": _EXPLANATION_SYSTEM},
        {
            "role": "user",
            "content": (
                f"User query: {query}\n\n"
                f"Agent outputs:\n{context}"
            ),
        },
    ]

    final_decision: dict[str, Any] = {}

    try:
        llm_result = await llm_router.complete(
            messages=messages,
            json_mode=True,
            temperature=0.1,
        )
        raw = llm_result.as_json()

        # Merge with real budget/fraud data (LLM might hallucinate numbers)
        # Always trust agent numbers over LLM-generated numbers
        budget = state.get("budget_status", {})
        fraud = state.get("fraud_score", {})
        processed = state.get("processed_data", {})

        final_decision = {
            "product_options": raw.get("product_options") or processed.get("products", []),
            "best_choice": raw.get("best_choice") or processed.get("best_choice", ""),
            "budget_status": {
                "can_afford": budget.get("can_afford", raw.get("budget_status", {}).get("can_afford", False)),
                "remaining_balance": budget.get("remaining_balance", raw.get("budget_status", {}).get("remaining_balance", 0)),
                "recommendation": budget.get("recommendation", "UNKNOWN"),
                "recommendation_reason": budget.get("recommendation_reason", ""),
            },
            "fraud_risk": {
                "risk_level": fraud.get("risk_level", raw.get("fraud_risk", {}).get("risk_level", "unknown")),
                "risk_score": fraud.get("risk_score", raw.get("fraud_risk", {}).get("risk_score", -1)),
                "reason": fraud.get("reason", raw.get("fraud_risk", {}).get("reason", "")),
                "flags": fraud.get("flags", []),
            },
            "explanation": raw.get("explanation", ""),
            "data_quality": {
                "agents_succeeded": succeeded,
                "agents_failed": failed,
                "confidence": round(len(succeeded) / 3, 2),
                "llm_provider": llm_result.provider.value,
                "llm_model": llm_result.model,
            },
        }

        logger.info(
            "[ExplanationNode] LLM synthesis done via %s | confidence=%.2f",
            llm_result.provider, len(succeeded) / 3,
        )

    except Exception as exc:
        logger.exception("[ExplanationNode] LLM call failed, using fallback: %s", exc)
        agent_errors["explanation"] = str(exc)
        await emitter.error(
            f"Explanation LLM failed ({exc}) — assembling from raw agent data.",
            step=STEP_EXPLANATION,
        )
        final_decision = _fallback_decision(state, succeeded, failed)

    # ── Emit final result event ─────────────────────────────────────────────
    can_afford = final_decision.get("budget_status", {}).get("can_afford", False)
    risk_level = final_decision.get("fraud_risk", {}).get("risk_level", "unknown")
    best = final_decision.get("best_choice", "")

    await emitter.result(
        f"✅ Decision ready | Budget: {'✅ SAFE' if can_afford else '❌ RISK'} | "
        f"Fraud: {risk_level.upper()} | Best choice: {best[:60] if best else 'N/A'}",
        step=STEP_FINAL,
        data=final_decision,
    )

    steps_taken.append(STEP_EXPLANATION)
    steps_taken.append(STEP_FINAL)

    return {
        **state,
        "final_decision": final_decision,
        "final_answer": final_decision.get("explanation") or final_decision.get("best_choice"),
        "steps_taken": steps_taken,
        "agent_errors": agent_errors,
    }
