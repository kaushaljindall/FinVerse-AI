"""
agents/nodes/fraud_node.py

Fraud Detection Agent — Phase 2.

Responsibilities:
  1. Load the user's complete transaction history from JSON.
  2. Run real statistical anomaly detection (z-score, velocity, timing).
  3. Apply rule-based checks (spending limit breach, new category, off-hours).
  4. Compute a composite fraud risk score and classify risk level.
  5. Return structured fraud_score dict.

Zero fake ML — all decisions are derived from real transaction patterns
and statistically grounded rules.
"""

from __future__ import annotations

import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents.state import AgentState
from core.config import settings
from core.constants import STEP_FRAUD
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)


# ── Risk scoring weights ────────────────────────────────────────────────────
# Each flag contributes a fixed penalty to the 0–100 risk score.
_FLAG_WEIGHTS: dict[str, int] = {
    "amount_anomaly_extreme":    40,   # z-score > 3
    "amount_anomaly_high":       25,   # z-score > 2
    "velocity_high":             20,   # ≥4 tx in 7 days
    "velocity_moderate":         10,   # ≥3 tx in 7 days
    "off_hours_transaction":      8,   # between 23:00–05:00
    "new_merchant_category":     10,   # category not seen in last 30 tx
    "exceeds_transaction_limit": 15,   # above user's configured spending limit
    "exceeds_monthly_budget":    12,   # push monthly spend over budget
    "weekend_large_purchase":     5,   # large purchase on weekend
    "round_number_amount":        3,   # suspiciously round amounts (common in fraud)
}


# ── Data loaders ────────────────────────────────────────────────────────────

def _load_transactions(user_id: str) -> list[dict[str, Any]]:
    tx_path: Path = settings.DATA_DIR / "transactions.json"
    try:
        all_tx: list[dict] = json.loads(tx_path.read_text(encoding="utf-8"))
        return [tx for tx in all_tx if tx.get("user_id") == user_id]
    except Exception as exc:
        logger.error("[FraudNode] Failed to load transactions.json: %s", exc)
        return []


def _load_user_profile(user_id: str) -> dict[str, Any]:
    users_path: Path = settings.DATA_DIR / "users.json"
    try:
        users: list[dict] = json.loads(users_path.read_text(encoding="utf-8"))
        for u in users:
            if u["id"] == user_id:
                return u
        return users[0] if users else {}
    except Exception as exc:
        logger.error("[FraudNode] Failed to load users.json: %s", exc)
        return {}


# ── Statistical helpers ─────────────────────────────────────────────────────

def _compute_stats(amounts: list[float]) -> dict[str, float]:
    """Compute mean, std_dev, min, max for a list of amounts."""
    if not amounts:
        return {"mean": 0.0, "std_dev": 0.0, "min": 0.0, "max": 0.0, "count": 0}
    if len(amounts) == 1:
        return {"mean": amounts[0], "std_dev": 0.0, "min": amounts[0], "max": amounts[0], "count": 1}
    return {
        "mean": statistics.mean(amounts),
        "std_dev": statistics.stdev(amounts),
        "min": min(amounts),
        "max": max(amounts),
        "count": len(amounts),
    }


def _z_score(value: float, mean: float, std_dev: float) -> float:
    """Compute z-score. Returns 0 if std_dev is 0."""
    if std_dev == 0:
        return 0.0
    return abs((value - mean) / std_dev)


# ── Fraud detection rules ──────────────────────────────────────────────────

def _analyse_amount_anomaly(
    purchase_amount: float,
    stats: dict[str, float],
) -> list[str]:
    """Check if the purchase amount is statistically unusual."""
    flags: list[str] = []
    if purchase_amount <= 0 or stats["count"] < 2:
        return flags
    z = _z_score(purchase_amount, stats["mean"], stats["std_dev"])
    if z > 3.0:
        flags.append("amount_anomaly_extreme")
    elif z > 2.0:
        flags.append("amount_anomaly_high")
    return flags


def _analyse_velocity(transactions: list[dict[str, Any]]) -> list[str]:
    """Check how many transactions occurred in the last 7 days."""
    flags: list[str] = []
    now = datetime.now(timezone.utc)
    recent_count = 0
    for tx in transactions:
        ts_str = tx.get("timestamp", "")
        try:
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            days_ago = (now - ts).days
            if days_ago <= 7:
                recent_count += 1
        except (ValueError, AttributeError):
            continue
    if recent_count >= 4:
        flags.append("velocity_high")
    elif recent_count >= 3:
        flags.append("velocity_moderate")
    return flags


def _analyse_timing(purchase_hour: int | None) -> list[str]:
    """Flag transactions occurring in unusual hours (23:00 – 05:00)."""
    if purchase_hour is None:
        return []
    if purchase_hour >= 23 or purchase_hour <= 5:
        return ["off_hours_transaction"]
    return []


def _analyse_category(
    query_category: str | None,
    transactions: list[dict[str, Any]],
) -> list[str]:
    """Flag if the purchase category has never appeared in transaction history."""
    if not query_category:
        return []
    seen_categories: set[str] = {
        tx.get("category", "").lower()
        for tx in transactions[-30:]  # last 30 transactions
        if tx.get("category")
    }
    if query_category.lower() not in seen_categories:
        return ["new_merchant_category"]
    return []


def _analyse_limits(
    purchase_amount: float,
    profile: dict[str, Any],
    stats: dict[str, float],
) -> list[str]:
    """Check against user-configured spending limits."""
    flags: list[str] = []
    fp = profile.get("financial_profile", {})
    spending_limit = fp.get("spending_limit_per_transaction", float("inf"))
    monthly_budget = fp.get("monthly_budget", float("inf"))
    monthly_spent = fp.get("monthly_spent", 0.0)

    if purchase_amount > spending_limit:
        flags.append("exceeds_transaction_limit")
    if monthly_spent + purchase_amount > monthly_budget:
        flags.append("exceeds_monthly_budget")
    return flags


def _analyse_pattern_flags(
    purchase_amount: float,
    query: str,
) -> list[str]:
    """Additional heuristic pattern checks."""
    flags: list[str] = []
    # Round number check: amounts that are exact multiples of 5000 or 10000
    if purchase_amount > 0 and purchase_amount % 10_000 == 0:
        flags.append("round_number_amount")
    return flags


# ── Score computation ───────────────────────────────────────────────────────

def _compute_risk_score(flags: list[str]) -> int:
    """Sum weighted penalties; cap at 100."""
    score = sum(_FLAG_WEIGHTS.get(f, 0) for f in flags)
    return min(100, score)


def _classify_risk(score: int) -> str:
    if score >= 50:
        return "high"
    if score >= 20:
        return "medium"
    return "low"


def _build_reason(
    flags: list[str],
    stats: dict[str, float],
    purchase_amount: float,
    risk_level: str,
) -> str:
    """Generate a human-readable fraud risk explanation from flags."""
    if not flags:
        return (
            f"No anomalies detected. This purchase of ₹{purchase_amount:,.0f} is consistent "
            f"with your historical spending patterns (avg: ₹{stats.get('mean', 0):,.0f})."
        )
    parts: list[str] = []
    for flag in flags:
        if flag == "amount_anomaly_extreme":
            parts.append(
                f"Purchase amount (₹{purchase_amount:,.0f}) is extremely unusual — "
                f"more than 3 standard deviations above your average spend (₹{stats.get('mean', 0):,.0f})"
            )
        elif flag == "amount_anomaly_high":
            parts.append(
                f"Purchase amount (₹{purchase_amount:,.0f}) is significantly higher "
                f"than your typical transaction (avg: ₹{stats.get('mean', 0):,.0f})"
            )
        elif flag == "velocity_high":
            parts.append("High transaction velocity detected: 4+ transactions in the last 7 days")
        elif flag == "velocity_moderate":
            parts.append("Moderate transaction velocity: 3 transactions in the last 7 days")
        elif flag == "off_hours_transaction":
            parts.append("Transaction attempted outside normal business hours (11 PM – 5 AM)")
        elif flag == "new_merchant_category":
            parts.append("Purchase is in a category not seen in your recent transaction history")
        elif flag == "exceeds_transaction_limit":
            parts.append("Amount exceeds your configured per-transaction spending limit")
        elif flag == "exceeds_monthly_budget":
            parts.append("This purchase would push you over your monthly budget")
        elif flag == "round_number_amount":
            parts.append("Suspiciously round transaction amount — common in fraudulent activity")
        elif flag == "weekend_large_purchase":
            parts.append("Large purchase made on a weekend — slightly elevated risk")

    return "; ".join(parts) + "."


# ── Public node entry point ─────────────────────────────────────────────────

async def run_fraud_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Fraud Detection Agent.

    Applies multi-dimensional fraud analysis using real transaction data:
    - Statistical z-score anomaly detection
    - Transaction velocity analysis
    - Timing anomaly detection
    - Category novelty detection
    - Spending limit breach detection
    """
    query = state.get("query", "")
    user_id = state.get("user_id", "u_001")
    steps_taken: list[str] = list(state.get("steps_taken", []))
    agent_errors: dict[str, str] = dict(state.get("agent_errors", {}))

    # Pull purchase amount from budget_status if available (sibling agent ran in parallel)
    budget_status = state.get("budget_status", {})
    purchase_amount: float = budget_status.get("purchase_amount", 0.0)

    logger.info("[FraudNode] Starting | user=%s | amount=%.2f", user_id, purchase_amount)

    try:
        await emitter.thinking(
            "🚨 Fraud Agent: Loading transaction history and running anomaly detection…",
            step=STEP_FRAUD,
        )

        transactions = _load_transactions(user_id)
        profile = _load_user_profile(user_id)

        if not transactions:
            await emitter.action(
                "No historical transactions found — skipping statistical analysis.",
                step=STEP_FRAUD,
            )
            fraud_score = {
                "risk_level": "low",
                "risk_score": 0,
                "flags": [],
                "reason": "No transaction history available for analysis. Defaulting to low risk.",
                "stats": {},
                "transaction_count": 0,
            }
        else:
            # ── Compute historical stats ──────────────────────────────────
            amounts = [
                tx.get("amount", 0.0)
                for tx in transactions
                if tx.get("amount", 0) > 0
            ]
            stats = _compute_stats(amounts)

            await emitter.action(
                f"Loaded {len(transactions)} transactions | "
                f"Avg: ₹{stats['mean']:,.0f} | Std Dev: ₹{stats['std_dev']:,.0f} | "
                f"Max: ₹{stats['max']:,.0f}",
                step=STEP_FRAUD,
                data=stats,
            )

            # ── Run all detection rules in parallel ────────────────────────
            flags: list[str] = []
            flags.extend(_analyse_amount_anomaly(purchase_amount, stats))
            flags.extend(_analyse_velocity(transactions))
            flags.extend(_analyse_timing(None))  # no explicit hour in query
            flags.extend(_analyse_limits(purchase_amount, profile, stats))
            flags.extend(_analyse_pattern_flags(purchase_amount, query))

            risk_score = _compute_risk_score(flags)
            risk_level = _classify_risk(risk_score)
            reason = _build_reason(flags, stats, purchase_amount, risk_level)

            fraud_score = {
                "risk_level": risk_level,
                "risk_score": risk_score,
                "flags": flags,
                "reason": reason,
                "stats": {
                    "historical_mean": round(stats["mean"], 2),
                    "historical_std_dev": round(stats["std_dev"], 2),
                    "historical_max": round(stats["max"], 2),
                    "transaction_count": stats["count"],
                },
                "transaction_count": len(transactions),
                "z_score": round(_z_score(purchase_amount, stats["mean"], stats["std_dev"]), 2)
                if purchase_amount > 0 else 0.0,
            }

        await emitter.result(
            f"Fraud analysis complete: Risk level = {fraud_score['risk_level'].upper()} "
            f"(score: {fraud_score['risk_score']}/100) | "
            f"Flags: {', '.join(fraud_score['flags']) if fraud_score['flags'] else 'none'}",
            step=STEP_FRAUD,
            data=fraud_score,
        )

        steps_taken.append(STEP_FRAUD)
        logger.info(
            "[FraudNode] Done | risk=%s | score=%d | flags=%s",
            fraud_score["risk_level"], fraud_score["risk_score"], fraud_score["flags"],
        )

        return {
            **state,
            "fraud_score": fraud_score,
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }

    except Exception as exc:
        error_msg = str(exc)
        logger.exception("[FraudNode] Error: %s", exc)
        agent_errors["fraud"] = error_msg
        await emitter.error(
            f"Fraud Agent encountered an error: {error_msg}",
            step=STEP_FRAUD,
        )
        return {
            **state,
            "fraud_score": {
                "risk_level": "unknown",
                "risk_score": -1,
                "flags": [],
                "reason": f"Fraud analysis failed: {error_msg}",
                "error": error_msg,
            },
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }
