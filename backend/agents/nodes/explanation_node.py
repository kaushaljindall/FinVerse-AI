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
You are FinVerse AI's senior financial analyst. You have received data from specialist \
agents — Search Intelligence, Budget Analysis, Fraud Detection, Compliance, and the \
Behavior Intelligence Agent — and must synthesise them into a clear, actionable, \
PERSONALISED final recommendation that references the user's actual spending habits.

Rules:
- Be concise, precise, and grounded in the data provided.
- ALWAYS reference the user's spending history and behavior patterns when relevant.
- Example personalization: "You usually spend ₹500–₹800 on food. This ₹2500 purchase is higher than your norm."
- Do NOT invent facts not present in the data.
- If an agent's data is missing, explicitly say so.
- Use plain language a non-technical user can understand.
- Highlight the most important finding first.
- Output ONLY valid JSON — no prose, no markdown fences.

Output schema (strictly follow this):
{
  "options": [
    {
      "name": "<product/investment name>",
      "price": "<price string or N/A>",
      "source": "<URL>",
      "rating": "<BUY/SELL/HOLD/NEUTRAL or analyst rating>"
    }
  ],
  "best_choice": "<top recommendation or key finding in one sentence>",
  "budget": {
    "can_afford": <true|false>,
    "remaining_balance": <number in INR>
  },
  "fraud": {
    "risk_level": "<low|medium|high|unknown>",
    "reason": "<one to two sentences>"
  },
  "compliance": {
    "is_allowed": <true|false>,
    "violations": [],
    "references": []
  },
  "behavior": {
    "spending_trend": "<increasing|stable|decreasing>",
    "anomalies": [],
    "insights": []
  },
  "personalized_explanation": "<3-5 sentence personalised narrative referencing user habits>",
  "explanation": "<2-4 sentence combined narrative for the user>",
  "method_used": "<tavily | browser>"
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
    budget = state.get("budget")
    if budget and "error" not in budget:
        sections.append(
            "[BUDGET AGENT OUTPUT]\n"
            + json.dumps(budget, indent=2, default=str)
        )
    else:
        err = budget.get("error", "unknown") if budget else "not run"
        sections.append(f"[BUDGET AGENT OUTPUT]\nFailed: {err}")

    # Fraud score
    fraud = state.get("fraud")
    if fraud and "error" not in fraud:
        sections.append("[FRAUD AGENT OUTPUT]\n" + json.dumps(fraud, indent=2, default=str))
    else:
        err = fraud.get("error", "unknown") if fraud else "not run"
        sections.append(f"[FRAUD AGENT OUTPUT]\nFailed: {err}")

    # Compliance status
    comp = state.get("compliance")
    if comp and "error" not in comp:
        sections.append("[COMPLIANCE AGENT OUTPUT]\n" + json.dumps(comp, indent=2, default=str))
    else:
        err = comp.get("error", "unknown") if comp else "not run"
        sections.append(f"[COMPLIANCE AGENT OUTPUT]\nFailed: {err}")

    # Behavior output
    behavior = state.get("behavior")
    if behavior and "error" not in behavior:
        personalization = behavior.get("personalization_context", "")
        sections.append(
            "[BEHAVIOR AGENT OUTPUT]\n"
            + json.dumps({
                "spending_trend": behavior.get("spending_trend"),
                "anomalies": behavior.get("anomalies", []),
                "insights": behavior.get("insights", []),
                "proactive_alerts": behavior.get("proactive_alerts", []),
                "monthly_summary": behavior.get("monthly_summary", {}),
                "category_spending": behavior.get("category_spending", {}),
            }, indent=2, default=str)
        )
        if personalization:
            sections.append("[USER PERSONALIZATION CONTEXT]\n" + personalization)
    else:
        err = behavior.get("error", "unknown") if behavior else "not run"
        sections.append(f"[BEHAVIOR AGENT OUTPUT]\nFailed: {err}")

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

    bs = state.get("budget", {})
    if bs and "error" not in bs:
        succeeded.append("budget")
    else:
        failed.append("budget")

    fs = state.get("fraud", {})
    if fs and "error" not in fs:
        succeeded.append("fraud")
    else:
        failed.append("fraud")

    cs = state.get("compliance", {})
    if cs and "error" not in cs:
        succeeded.append("compliance")
    else:
        failed.append("compliance")

    bs2 = state.get("behavior", {})
    if bs2 and "error" not in bs2:
        succeeded.append("behavior")
    else:
        failed.append("behavior")

    return succeeded, failed


# ── Fallback final_decision (when LLM call fails) ──────────────────────────

def _fallback_decision(state: AgentState, succeeded: list[str], failed: list[str]) -> dict[str, Any]:
    """Assemble a best-effort decision from raw state without LLM."""
    processed = state.get("processed_data") or {}
    budget = state.get("budget") or {}
    fraud = state.get("fraud") or {}

    products = processed.get("products", [])
    return {
        "options": products,
        "best_choice": processed.get("best_choice", "Insufficient data — see individual agent results."),
        "budget": {
            "can_afford": budget.get("can_afford", False),
            "remaining_balance": budget.get("remaining_balance", 0),
        },
        "fraud": {
            "risk_level": fraud.get("risk_level", "unknown"),
            "reason": fraud.get("reason", "Fraud data unavailable."),
        },
        "compliance": state.get("compliance", {
            "is_allowed": True,
            "violations": [],
            "references": []
        }),
        "behavior": {
            "spending_trend": (state.get("behavior") or {}).get("spending_trend", "unknown"),
            "anomalies": (state.get("behavior") or {}).get("anomalies", []),
            "insights": (state.get("behavior") or {}).get("insights", []),
        },
        "personalized_explanation": (
            f"Analysis completed with partial data. "
            f"Agents succeeded: {', '.join(succeeded) or 'none'}. "
            f"Agents failed: {', '.join(failed) or 'none'}. "
            "Please review individual agent outputs above."
        ),
        "explanation": (
            f"Analysis completed with partial data. "
            f"Agents succeeded: {', '.join(succeeded) or 'none'}. "
        ),
        "method_used": processed.get("method_used", "unknown")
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

    decision: dict[str, Any] = {}

    try:
        llm_result = await llm_router.complete(
            messages=messages,
            json_mode=True,
            temperature=0.1,
        )
        raw = llm_result.as_json()

        # Merge with real budget/fraud/behavior data
        # Always trust agent numbers over LLM-generated numbers
        budget = state.get("budget") or {}
        fraud = state.get("fraud") or {}
        processed = state.get("processed_data") or {}
        behavior = state.get("behavior") or {}

        decision = {
            "options": raw.get("options") or processed.get("products", []),
            "best_choice": raw.get("best_choice") or processed.get("best_choice", ""),
            "budget": {
                "can_afford": budget.get("can_afford", raw.get("budget", {}).get("can_afford", False)),
                "remaining_balance": budget.get("remaining_balance", raw.get("budget", {}).get("remaining_balance", 0))
            },
            "fraud": {
                "risk_level": fraud.get("risk_level", raw.get("fraud", {}).get("risk_level", "unknown")),
                "reason": fraud.get("reason", raw.get("fraud", {}).get("reason", ""))
            },
            "compliance": state.get("compliance", raw.get("compliance", {})),
            "behavior": {
                "spending_trend": behavior.get("spending_trend", raw.get("behavior", {}).get("spending_trend", "unknown")),
                "anomalies": behavior.get("anomalies", raw.get("behavior", {}).get("anomalies", [])),
                "insights": behavior.get("insights", raw.get("behavior", {}).get("insights", [])),
            },
            "personalized_explanation": (
                raw.get("personalized_explanation")
                or behavior.get("personalization_context", "")
                or raw.get("explanation", "")
            ),
            "explanation": raw.get("explanation", ""),
            "method_used": processed.get("method_used", raw.get("method_used", "tavily")),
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
        decision = _fallback_decision(state, succeeded, failed)

    # ── Emit final result event ─────────────────────────────────────────────
    can_afford = decision.get("budget", {}).get("can_afford", False)
    risk_level = decision.get("fraud", {}).get("risk_level", "unknown")
    best = decision.get("best_choice", "")

    await emitter.result(
        f"✅ Decision ready | Budget: {'✅ SAFE' if can_afford else '❌ RISK'} | "
        f"Fraud: {risk_level.upper()} | Best choice: {best[:60] if best else 'N/A'}",
        step=STEP_FINAL,
        data=decision,
    )

    steps_taken.append(STEP_EXPLANATION)
    steps_taken.append(STEP_FINAL)

    return {
        **state,
        "decision": decision,
        "final_answer": decision.get("explanation") or decision.get("best_choice"),
        "steps_taken": steps_taken,
        "agent_errors": agent_errors,
    }
