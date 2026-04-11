"""
agents/nodes/budget_node.py

Budget Intelligence Agent — Phase 2.

Responsibilities:
  1. Load the user's financial profile from JSON storage.
  2. Extract a purchase amount from the query (regex + LLM fallback).
  3. Calculate real affordability metrics.
  4. Return structured budget_status dict.

No dummy logic — all numbers come from real user data.
"""

from __future__ import annotations

import asyncio
import json
import re
import statistics
from pathlib import Path
from typing import Any

from agents.state import AgentState
from core.config import settings
from core.constants import STEP_BUDGET
from core.llm_router import llm_router
from core.logger import get_logger
from streaming.emitter import StreamEmitter

logger = get_logger(__name__)

# ── Regex patterns to extract monetary amounts from natural language ───────
_PRICE_PATTERNS = [
    # ₹1,20,000  or  Rs. 50,000
    r"(?:₹|rs\.?\s*|inr\s*)([0-9,]+(?:\.[0-9]+)?)\s*(?:k|l|lakh|cr|crore)?",
    # 50000 rupees / rupees 50000
    r"([0-9,]+(?:\.[0-9]{2})?)\s*(?:rupees?|inr)",
    # bare number with optional commas > 1000  (last resort)
    r"\b([1-9][0-9,]{3,})\b",
]

_LLM_BUDGET_SYSTEM = """\
You are a financial assistant. Extract the purchase price or budget amount from the user query.

Return ONLY valid JSON:
{
  "amount": <number in INR, 0 if not found>,
  "currency": "INR",
  "confidence": <0.0 to 1.0>,
  "item_description": "<what the user wants to buy>"
}

Rules:
- Convert lakhs to absolute: 1.5 lakh = 150000
- Convert k to absolute: 50k = 50000
- If no amount is mentioned, set amount to 0 and confidence to 0.
"""


# ── Step 1: Load user financial profile ────────────────────────────────────

def _load_user_profile(user_id: str) -> dict[str, Any]:
    """Read user data from JSON file. Returns default profile if user not found."""
    users_path: Path = settings.DATA_DIR / "users.json"
    try:
        users: list[dict] = json.loads(users_path.read_text(encoding="utf-8"))
        for user in users:
            if user["id"] == user_id:
                return user
        # fallback to first user
        return users[0] if users else {}
    except Exception as exc:
        logger.error("[BudgetNode] Failed to load users.json: %s", exc)
        return {}


def _load_user_transactions(user_id: str) -> list[dict[str, Any]]:
    """Load transaction history for a specific user."""
    tx_path: Path = settings.DATA_DIR / "transactions.json"
    try:
        all_tx: list[dict] = json.loads(tx_path.read_text(encoding="utf-8"))
        return [tx for tx in all_tx if tx.get("user_id") == user_id]
    except Exception as exc:
        logger.error("[BudgetNode] Failed to load transactions.json: %s", exc)
        return []


# ── Step 2: Extract purchase amount from query ──────────────────────────────

def _regex_extract_amount(query: str) -> float | None:
    """Try regex patterns to extract a monetary amount from the query."""
    text = query.lower()
    for pattern in _PRICE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            raw = match.group(1).replace(",", "")
            try:
                amount = float(raw)
                # Handle multipliers
                suffix = text[match.end():match.end() + 6].strip()
                if "lakh" in suffix or " l " in suffix:
                    amount *= 100_000
                elif "cr" in suffix:
                    amount *= 10_000_000
                elif "k" in suffix[:2]:
                    amount *= 1_000
                if amount >= 100:  # ignore noise < ₹100
                    return amount
            except ValueError:
                continue
    return None


async def _llm_extract_amount(query: str) -> dict[str, Any]:
    """Use LLM to extract purchase intent when regex fails."""
    messages = [
        {"role": "system", "content": _LLM_BUDGET_SYSTEM},
        {"role": "user", "content": f"User query: {query}"},
    ]
    try:
        result = await llm_router.complete(messages=messages, json_mode=True, temperature=0.0)
        return result.as_json()
    except Exception as exc:
        logger.warning("[BudgetNode] LLM extraction failed: %s", exc)
        return {"amount": 0, "confidence": 0.0, "item_description": "unknown"}


# ── Step 3: Compute affordability ──────────────────────────────────────────

def _compute_budget_status(
    profile: dict[str, Any],
    transactions: list[dict[str, Any]],
    purchase_amount: float,
    item_description: str,
) -> dict[str, Any]:
    """
    Pure computation — no I/O. Calculates all affordability metrics from
    real user data.
    """
    fp = profile.get("financial_profile", {})
    balance = fp.get("account_balance", 0.0)
    monthly_budget = fp.get("monthly_budget", 0.0)
    monthly_spent = fp.get("monthly_spent", 0.0)
    spending_limit = fp.get("spending_limit_per_transaction", float("inf"))
    currency = fp.get("currency", "INR")

    # Calculate this month's actual spend from transactions
    actual_monthly_spend = sum(
        tx.get("amount", 0.0) for tx in transactions
        if tx.get("type") in ("purchase", "buy")
    )
    # Use persisted monthly_spent if no transaction data
    if actual_monthly_spend == 0.0:
        actual_monthly_spend = monthly_spent

    remaining_monthly_budget = max(0.0, monthly_budget - actual_monthly_spend)
    remaining_balance = balance - purchase_amount

    # Affordability flags
    can_afford_balance = balance >= purchase_amount
    within_monthly_budget = purchase_amount <= remaining_monthly_budget
    within_transaction_limit = purchase_amount <= spending_limit

    # Overall affordability
    can_afford = can_afford_balance and within_transaction_limit

    # Budget health score (0–100)
    budget_health = 100
    if not can_afford_balance:
        budget_health -= 50
    if not within_monthly_budget:
        budget_health -= 30
    if not within_transaction_limit:
        budget_health -= 20

    # Recommendation
    if can_afford and within_monthly_budget:
        recommendation = "SAFE"
        recommendation_reason = (
            f"Purchase of {currency} {purchase_amount:,.0f} is within your balance "
            f"and monthly budget. Remaining balance after purchase: {currency} {remaining_balance:,.0f}."
        )
    elif can_afford and not within_monthly_budget:
        recommendation = "CAUTION"
        recommendation_reason = (
            f"You can afford this ({currency} {remaining_balance:,.0f} remaining after purchase), "
            f"but it exceeds your monthly budget by {currency} {purchase_amount - remaining_monthly_budget:,.0f}."
        )
    else:
        recommendation = "NOT RECOMMENDED"
        recommendation_reason = (
            f"Insufficient balance. You need {currency} {purchase_amount - balance:,.0f} more. "
            f"Current balance: {currency} {balance:,.0f}."
        )

    return {
        "can_afford": can_afford,
        "recommendation": recommendation,
        "recommendation_reason": recommendation_reason,
        "currency": currency,
        "account_balance": round(balance, 2),
        "purchase_amount": round(purchase_amount, 2),
        "remaining_balance": round(remaining_balance, 2),
        "monthly_budget": round(monthly_budget, 2),
        "monthly_spent_so_far": round(actual_monthly_spend, 2),
        "remaining_monthly_budget": round(remaining_monthly_budget, 2),
        "within_monthly_budget": within_monthly_budget,
        "within_transaction_limit": within_transaction_limit,
        "spending_limit_per_transaction": round(spending_limit, 2),
        "budget_health_score": max(0, budget_health),
        "item_description": item_description,
        "user_name": profile.get("name", "User"),
    }


# ── Public node entry point ─────────────────────────────────────────────────

async def run_budget_node(state: AgentState, emitter: StreamEmitter) -> AgentState:
    """
    Budget Intelligence Agent.

    Reads real user financial data and calculates whether the queried
    purchase is affordable. Streams status at each step.
    """
    query = state.get("query", "")
    user_id = state.get("user_id", "u_001")
    steps_taken: list[str] = list(state.get("steps_taken", []))
    agent_errors: dict[str, str] = dict(state.get("agent_errors", {}))

    logger.info("[BudgetNode] Starting | user=%s | query='%s'", user_id, query[:60])

    try:
        await emitter.thinking(
            "💰 Budget Agent: Loading your financial profile and analysing affordability…",
            step=STEP_BUDGET,
        )

        # ── Load data ──────────────────────────────────────────────────────
        profile = _load_user_profile(user_id)
        transactions = _load_user_transactions(user_id)

        if not profile:
            raise ValueError(f"No financial profile found for user '{user_id}'.")

        await emitter.action(
            f"Financial profile loaded for {profile.get('name', user_id)} "
            f"({len(transactions)} transactions in history).",
            step=STEP_BUDGET,
        )

        # ── Extract purchase amount ─────────────────────────────────────────
        purchase_amount = _regex_extract_amount(query)
        item_description = "unknown item"

        if purchase_amount is None:
            await emitter.thinking(
                "No explicit price found — using LLM to infer budget intent…",
                step=STEP_BUDGET,
            )
            llm_result = await _llm_extract_amount(query)
            purchase_amount = float(llm_result.get("amount", 0.0))
            item_description = llm_result.get("item_description", "unknown item")
        else:
            # Use LLM to get item description even if price was found
            llm_result = await _llm_extract_amount(query)
            item_description = llm_result.get("item_description", "unknown item")

        await emitter.action(
            f"Purchase intent: {item_description} @ ₹{purchase_amount:,.0f} detected.",
            step=STEP_BUDGET,
            data={"purchase_amount": purchase_amount, "item": item_description},
        )

        # ── Compute affordability ─────────────────────────────────────────
        budget_status = _compute_budget_status(
            profile, transactions, purchase_amount, item_description
        )

        rec = budget_status["recommendation"]
        balance = budget_status["account_balance"]
        await emitter.result(
            f"Budget verdict: {rec} | Balance: ₹{balance:,.0f} | "
            f"Can afford: {'✅' if budget_status['can_afford'] else '❌'}",
            step=STEP_BUDGET,
            data=budget_status,
        )

        steps_taken.append(STEP_BUDGET)
        logger.info(
            "[BudgetNode] Done | verdict=%s | amount=%.2f | balance=%.2f",
            rec, purchase_amount, balance,
        )

        return {
            **state,
            "budget_status": budget_status,
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }

    except Exception as exc:
        error_msg = str(exc)
        logger.exception("[BudgetNode] Error: %s", exc)
        agent_errors["budget"] = error_msg
        await emitter.error(
            f"Budget Agent encountered an error: {error_msg}",
            step=STEP_BUDGET,
        )
        return {
            **state,
            "budget_status": {
                "can_afford": False,
                "recommendation": "UNKNOWN",
                "recommendation_reason": f"Budget analysis failed: {error_msg}",
                "error": error_msg,
            },
            "steps_taken": steps_taken,
            "agent_errors": agent_errors,
        }
