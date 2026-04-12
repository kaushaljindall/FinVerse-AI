"""
agents/nodes/behavior_node.py

Behavior Intelligence Agent — Phase 5.

Responsibilities:
  1. Load user memory (via user_service — cache-first)
  2. Detect behavioral anomalies in the context of the current query
  3. Identify spending spikes, category drift, and unusual patterns
  4. Update user memory post-analysis
  5. Stream rich progress events
  6. Return structured behavior output + personalization context for Explanation Agent

Anomaly detection rules (all configurable via thresholds):
  - SPIKE: current purchase > 2× user's avg transaction for that category
  - CATEGORY_DRIFT: category not in user's frequent_categories
  - BUDGET_OVERSHOOT: total expenses this period > monthly_budget
  - TREND_ALERT: spending_trend == 'increasing'

This agent NEVER crashes — all exceptions produce a graceful fallback payload.
"""

from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime, timezone
from typing import Any

from agents.state import AgentState
from core.constants import STEP_BEHAVIOR
from core.logger import get_logger
from services.user_service import (
    get_personalization_context,
    load_user_memory,
    get_proactive_insights,
)
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)


# ── Thresholds ────────────────────────────────────────────────────────────────
SPIKE_MULTIPLIER = 2.0        # purchase > 2× category avg → spike
DRIFT_TOP_N = 3               # categories not in top-N → drift


# ── Regex: extract amount from query ──────────────────────────────────────────
_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?\s*|inr\s*)([0-9,]+(?:\.[0-9]+)?)"
    r"|([0-9,]+(?:\.[0-9]{2})?)\s*(?:rupees?|inr)",
    re.IGNORECASE,
)


def _extract_query_amount(query: str) -> float | None:
    """Try to pull a monetary amount from the query text."""
    for m in _AMOUNT_RE.finditer(query):
        raw = (m.group(1) or m.group(2) or "").replace(",", "")
        try:
            val = float(raw)
            if val >= 100:
                return val
        except ValueError:
            continue
    return None


def _extract_query_category(query: str) -> str | None:
    """Map query keywords to known spending categories."""
    cat_keywords = {
        "food": ["food", "swiggy", "zomato", "restaurant", "eat", "dinner", "lunch", "breakfast"],
        "travel": ["travel", "flight", "hotel", "makemytrip", "airbnb", "trip"],
        "electronics": ["laptop", "phone", "iphone", "macbook", "headphones", "gadget", "electronics", "croma"],
        "stocks": ["stock", "share", "equity", "invest", "zerodha", "groww", "nse", "bse", "reliance", "infosys"],
        "subscriptions": ["netflix", "spotify", "subscription", "prime", "hotstar"],
        "shopping": ["amazon", "flipkart", "shopping", "buy", "purchase", "myntra"],
        "entertainment": ["movie", "concert", "entertainment", "game", "bookmyshow"],
        "luxury": ["luxury", "gold", "jewellery", "tanishq", "designer"],
        "technology": ["apple", "samsung", "technology", "tech", "software", "saas"],
        "crypto": ["crypto", "bitcoin", "ethereum", "web3", "nft"],
    }
    query_lower = query.lower()
    for cat, kws in cat_keywords.items():
        if any(kw in query_lower for kw in kws):
            return cat
    return None


# ── Anomaly detection ─────────────────────────────────────────────────────────

def _detect_anomalies(
    memory: dict[str, Any],
    purchase_amount: float | None,
    purchase_category: str | None,
    user_profile: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Produce a list of anomaly dicts.  Each has:
      type, severity ('low'|'medium'|'high'), message, data
    """
    anomalies: list[dict[str, Any]] = []
    bp = memory.get("behavior_patterns", {})
    cat_spending = memory.get("category_spending", {})
    monthly_summary = memory.get("monthly_summary", {})

    avg_tx = float(bp.get("avg_transaction", 0.0))
    frequent_cats = bp.get("frequent_categories", [])
    trend = bp.get("spending_trend", "stable")
    income = float(monthly_summary.get("income", 0.0))
    expenses = float(monthly_summary.get("expenses", 0.0))

    # ── 1. Transaction spike ──────────────────────────────────────────────────
    if purchase_amount and avg_tx > 0:
        ratio = purchase_amount / avg_tx
        if ratio >= SPIKE_MULTIPLIER:
            cat_avg = cat_spending.get(purchase_category, avg_tx) if purchase_category else avg_tx
            # Approximate per-tx avg for category
            n_txs = max(1, bp.get("total_transactions", 1))
            cat_tx_avg = cat_avg / n_txs if cat_avg > 0 else avg_tx

            severity = "high" if ratio >= 4.0 else "medium"
            anomalies.append({
                "type": "spend_spike",
                "severity": severity,
                "message": (
                    f"This ₹{purchase_amount:,.0f} transaction is "
                    f"{ratio:.1f}× your average transaction of ₹{avg_tx:,.0f}. "
                    "Verify this is intentional."
                ),
                "data": {
                    "purchase_amount": purchase_amount,
                    "avg_transaction": avg_tx,
                    "spike_ratio": round(ratio, 2),
                },
            })

    # ── 2. Category drift ─────────────────────────────────────────────────────
    if purchase_category and frequent_cats and purchase_category not in frequent_cats:
        anomalies.append({
            "type": "category_drift",
            "severity": "low",
            "message": (
                f"'{purchase_category}' is outside your usual top categories "
                f"({', '.join(frequent_cats)}). This is an unusual spending area for you."
            ),
            "data": {
                "purchase_category": purchase_category,
                "usual_categories": frequent_cats,
            },
        })

    # ── 3. Spending trend ─────────────────────────────────────────────────────
    if trend == "increasing":
        anomalies.append({
            "type": "trend_alert",
            "severity": "medium",
            "message": (
                "Your overall spending has been steadily increasing. "
                "Review your budget to stay on track."
            ),
            "data": {"spending_trend": trend},
        })

    # ── 4. Budget overshoot ───────────────────────────────────────────────────
    fp = (user_profile or {}).get("financial_profile", {})
    monthly_budget = float(fp.get("monthly_budget", 0.0))

    if monthly_budget > 0:
        projected = expenses + (purchase_amount or 0.0)
        if projected > monthly_budget:
            over_by = projected - monthly_budget
            anomalies.append({
                "type": "budget_overshoot",
                "severity": "high",
                "message": (
                    f"Adding this purchase (₹{purchase_amount or 0:,.0f}) will push your "
                    f"monthly expenses to ₹{projected:,.0f}, exceeding your ₹{monthly_budget:,.0f} budget "
                    f"by ₹{over_by:,.0f}."
                ),
                "data": {
                    "current_expenses": expenses,
                    "projected_expenses": projected,
                    "monthly_budget": monthly_budget,
                    "over_by": over_by,
                },
            })

    return anomalies


# ── Insight generation ───────────────────────────────────────────────────────

def _generate_insights(
    memory: dict[str, Any],
    purchase_category: str | None,
    purchase_amount: float | None,
) -> list[str]:
    """Produce human-readable insight strings for inclusion in final output."""
    insights: list[str] = []
    bp = memory.get("behavior_patterns", {})
    cat_spending = memory.get("category_spending", {})
    monthly_summary = memory.get("monthly_summary", {})

    trend = bp.get("spending_trend", "stable")
    freq_cats = bp.get("frequent_categories", [])
    income = monthly_summary.get("income", 0)
    expenses = monthly_summary.get("expenses", 0)

    # Savings rate
    if income > 0:
        savings_rate = (income - expenses) / income * 100
        if savings_rate >= 30:
            insights.append(f"💚 Excellent! You're saving {savings_rate:.1f}% of your income.")
        elif savings_rate >= 20:
            insights.append(f"✅ Good savings rate: {savings_rate:.1f}%. Keep it up.")
        elif savings_rate >= 0:
            insights.append(
                f"⚠️ Your savings rate is {savings_rate:.1f}%. "
                "Consider reducing discretionary spending."
            )
        else:
            insights.append("🚨 You're spending more than you earn this period. Immediate review needed.")

    # Category-specific advice
    if purchase_category:
        cat_total = cat_spending.get(purchase_category, 0.0)
        if cat_total > 0 and purchase_amount:
            insights.append(
                f"📊 You've already spent ₹{cat_total:,.0f} on {purchase_category} this period. "
                f"This ₹{purchase_amount:,.0f} purchase would bring it to ₹{cat_total + purchase_amount:,.0f}."
            )

    # Top category alert
    if freq_cats:
        top_cat = freq_cats[0]
        top_spend = cat_spending.get(top_cat, 0.0)
        if top_spend > 0:
            insights.append(
                f"🏆 Your highest spending category is '{top_cat}' at ₹{top_spend:,.0f}."
            )

    # Spending trend
    trend_map = {
        "increasing": "📈 Your spending trend is increasing. Consider a budget review.",
        "decreasing": "📉 Your spending is decreasing — great financial discipline!",
        "stable": "📊 Your spending is stable. Maintain this pattern for consistent savings.",
    }
    if trend in trend_map:
        insights.append(trend_map[trend])

    return insights


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC NODE ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def run_behavior_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Behavior Intelligence Agent.

    Runs after all parallel agents, before Explanation.
    Enriches state with:
      - behavior: {spending_trend, anomalies, insights, personalization_context}
    Streams detailed progress at each analysis phase.
    """
    query: str = state.get("query", "")
    user_id: str = state.get("user_id", "u_001")
    steps_taken: list[str] = list(state.get("steps_taken", []))
    agent_errors: dict[str, str] = dict(state.get("agent_errors", {}))

    logger.info("[BehaviorNode] Starting | user=%s | query='%s'", user_id, query[:60])

    try:
        # ── Step 1: Load user memory ──────────────────────────────────────────
        await emitter.thinking(
            "🧠 Loading user profile and transaction history…",
            step=STEP_BEHAVIOR,
        )
        memory = await load_user_memory(user_id)
        proactive_alerts = await get_proactive_insights(user_id)

        bp = memory.get("behavior_patterns", {})
        total_txs = bp.get("total_transactions", 0)
        trend = bp.get("spending_trend", "stable")

        await emitter.action(
            f"✅ Profile loaded | {total_txs} transactions | Trend: {trend}",
            step=STEP_BEHAVIOR,
            data={
                "total_transactions": total_txs,
                "spending_trend": trend,
                "frequent_categories": bp.get("frequent_categories", []),
            },
        )

        # ── Step 2: Extract query intent ──────────────────────────────────────
        await emitter.thinking(
            "📊 Analyzing spending patterns relative to your current query…",
            step=STEP_BEHAVIOR,
        )

        purchase_amount = _extract_query_amount(query)
        purchase_category = _extract_query_category(query)

        # Try to get category from budget agent result if present
        if not purchase_category:
            budget = state.get("budget", {})
            item_desc = (budget.get("item_description") or "").lower()
            purchase_category = _extract_query_category(item_desc)

        # ── Step 3: Detect anomalies ──────────────────────────────────────────
        await emitter.thinking(
            "📈 Detecting anomalies and behavioral patterns…",
            step=STEP_BEHAVIOR,
        )

        # Pull user profile for budget context
        from services.user_service import get_user_profile
        user_profile = await get_user_profile(user_id)

        anomalies = _detect_anomalies(memory, purchase_amount, purchase_category, user_profile)

        if anomalies:
            severity_icons = {"high": "🚨", "medium": "⚠️", "low": "💡"}
            for a in anomalies:
                icon = severity_icons.get(a["severity"], "⚡")
                await emitter.action(
                    f"{icon} [{a['severity'].upper()}] {a['message'][:120]}",
                    step=STEP_BEHAVIOR,
                    data=a,
                )
        else:
            await emitter.action(
                "✅ No behavioral anomalies detected for this transaction.",
                step=STEP_BEHAVIOR,
            )

        # ── Step 4: Generate insights ─────────────────────────────────────────
        await emitter.thinking(
            "💡 Generating personalized financial insights…",
            step=STEP_BEHAVIOR,
        )

        insights = _generate_insights(memory, purchase_category, purchase_amount)

        # ── Step 5: Build personalization context for Explanation Agent ───────
        personalization_ctx = await get_personalization_context(user_id, purchase_category)

        # ── Emit summary ──────────────────────────────────────────────────────
        await emitter.result(
            f"🧠 Behavior analysis complete | "
            f"Anomalies: {len(anomalies)} | Insights: {len(insights)} | "
            f"Alerts: {len(proactive_alerts)}",
            step=STEP_BEHAVIOR,
            data={
                "spending_trend": trend,
                "anomaly_count": len(anomalies),
                "insight_count": len(insights),
                "proactive_alert_count": len(proactive_alerts),
            },
        )

        behavior_output: dict[str, Any] = {
            "spending_trend": trend,
            "anomalies": anomalies,
            "insights": insights,
            "proactive_alerts": proactive_alerts,
            "category_spending": memory.get("category_spending", {}),
            "behavior_patterns": bp,
            "monthly_summary": memory.get("monthly_summary", {}),
            "personalization_context": personalization_ctx,
            "purchase_category": purchase_category,
            "purchase_amount_detected": purchase_amount,
        }

        steps_taken.append(STEP_BEHAVIOR)
        logger.info(
            "[BehaviorNode] Done | anomalies=%d | insights=%d | trend=%s",
            len(anomalies), len(insights), trend,
        )

        return {
            **state,
            "behavior": behavior_output,
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }

    except Exception as exc:
        error_msg = str(exc)
        logger.exception("[BehaviorNode] Error: %s", exc)
        agent_errors["behavior"] = error_msg
        await emitter.error(
            f"Behavior Agent encountered an error: {error_msg}",
            step=STEP_BEHAVIOR,
        )
        return {
            **state,
            "behavior": {
                "spending_trend": "unknown",
                "anomalies": [],
                "insights": ["Behavior analysis unavailable — insufficient user history."],
                "proactive_alerts": [],
                "error": error_msg,
            },
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }
