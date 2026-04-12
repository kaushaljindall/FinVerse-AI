"""
services/user_service.py

Phase 5 — User Memory + Personalization Layer.

Responsibilities:
  - Load and cache user memory from JSON storage
  - Compute real-time behavior patterns from transaction history
  - Add new transactions and persist them
  - Generate proactive insights & spending alerts
  - Provide personalization context to other agents

Design principles:
  - In-process LRU cache (dict) avoids re-reading JSON on every request
  - All pattern computation is pure (no LLM) — deterministic and fast
  - Cache invalidated on every write so data is always fresh post-mutation
  - System NEVER crashes on missing / partial user data — falls back gracefully
"""

from __future__ import annotations

import asyncio
import json
import statistics
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.config import settings
from core.logger import get_logger
from core.auth import get_password_hash, verify_password

logger = get_logger(__name__)

# ── Runtime cache: user_id → full user dict (invalidated on write) ──────────
_USER_CACHE: dict[str, dict[str, Any]] = {}
_CACHE_LOCK = asyncio.Lock()

# Canonical spending categories (extend as needed)
KNOWN_CATEGORIES = [
    "food", "shopping", "travel", "electronics",
    "subscriptions", "stocks", "entertainment",
    "luxury", "technology", "crypto", "healthcare", "utilities",
]

# ── File paths ───────────────────────────────────────────────────────────────

def _users_path() -> Path:
    return settings.DATA_DIR / "users.json"


def _transactions_path() -> Path:
    return settings.DATA_DIR / "transactions.json"


# ══════════════════════════════════════════════════════════════════════════════
# LOW-LEVEL FILE IO (sync — called from async wrappers or startup)
# ══════════════════════════════════════════════════════════════════════════════

def _read_users() -> list[dict[str, Any]]:
    path = _users_path()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.error("[UserService] Failed to read users.json: %s", exc)
        return []


def _write_users(users: list[dict[str, Any]]) -> None:
    path = _users_path()
    try:
        path.write_text(json.dumps(users, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        logger.error("[UserService] Failed to write users.json: %s", exc)
        raise


def _read_transactions() -> list[dict[str, Any]]:
    path = _transactions_path()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.error("[UserService] Failed to read transactions.json: %s", exc)
        return []


def _write_transactions(txs: list[dict[str, Any]]) -> None:
    path = _transactions_path()
    try:
        path.write_text(json.dumps(txs, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        logger.error("[UserService] Failed to write transactions.json: %s", exc)
        raise


# ══════════════════════════════════════════════════════════════════════════════
# BEHAVIOR PATTERN COMPUTATION (pure / no I/O)
# ══════════════════════════════════════════════════════════════════════════════

def _compute_category_spending(transactions: list[dict[str, Any]]) -> dict[str, float]:
    """Sum transaction amounts by category."""
    totals: dict[str, float] = {cat: 0.0 for cat in KNOWN_CATEGORIES}
    for tx in transactions:
        cat = tx.get("category", "shopping")
        if cat not in totals:
            totals[cat] = 0.0
        totals[cat] += float(tx.get("amount", 0.0))
    return {k: round(v, 2) for k, v in totals.items()}


def _compute_spending_trend(transactions: list[dict[str, Any]]) -> str:
    """
    Classify spend trend as 'increasing', 'stable', or 'decreasing'.

    Strategy: compare total spend in the most-recent half of the transaction
    window vs. the older half.  Requires at least 4 transactions.
    """
    if len(transactions) < 4:
        return "stable"

    sorted_tx = sorted(transactions, key=lambda t: t.get("timestamp", ""))
    mid = len(sorted_tx) // 2
    older_total = sum(float(t.get("amount", 0)) for t in sorted_tx[:mid])
    recent_total = sum(float(t.get("amount", 0)) for t in sorted_tx[mid:])

    if older_total == 0:
        return "stable"

    change_pct = (recent_total - older_total) / older_total * 100

    if change_pct > 15:
        return "increasing"
    elif change_pct < -15:
        return "decreasing"
    return "stable"


def _compute_frequent_categories(transactions: list[dict[str, Any]], top_n: int = 3) -> list[str]:
    counts = Counter(tx.get("category", "shopping") for tx in transactions)
    return [cat for cat, _ in counts.most_common(top_n)]


def _compute_behavior_patterns(transactions: list[dict[str, Any]]) -> dict[str, Any]:
    """Derive all behavior signals from raw transactions.  Zero I/O."""
    if not transactions:
        return {
            "avg_transaction": 0.0,
            "frequent_categories": [],
            "spending_trend": "stable",
            "last_computed_at": datetime.now(timezone.utc).isoformat(),
            "total_transactions": 0,
            "weekly_avg_spend": 0.0,
            "largest_transaction": 0.0,
            "smallest_transaction": 0.0,
        }

    amounts = [float(tx.get("amount", 0.0)) for tx in transactions]
    avg_tx = statistics.mean(amounts) if amounts else 0.0

    # Weekly avg: assume all transactions spread over 4 weeks
    total_spend = sum(amounts)
    n_weeks = max(1, len(transactions) // 2)  # rough weekly bucketing
    weekly_avg = total_spend / n_weeks

    return {
        "avg_transaction": round(avg_tx, 2),
        "frequent_categories": _compute_frequent_categories(transactions),
        "spending_trend": _compute_spending_trend(transactions),
        "last_computed_at": datetime.now(timezone.utc).isoformat(),
        "total_transactions": len(transactions),
        "weekly_avg_spend": round(weekly_avg, 2),
        "largest_transaction": round(max(amounts), 2),
        "smallest_transaction": round(min(amounts), 2),
    }


def _compute_monthly_summary(
    user: dict[str, Any],
    transactions: list[dict[str, Any]],
) -> dict[str, float]:
    fp = user.get("financial_profile", {})
    income = float(fp.get("monthly_income", 0.0))
    # Use actual transaction totals as ground truth for expenses
    expenses = sum(float(t.get("amount", 0.0)) for t in transactions)
    if expenses == 0.0:
        expenses = float(fp.get("monthly_spent", 0.0))
    return {"income": round(income, 2), "expenses": round(expenses, 2)}


# ══════════════════════════════════════════════════════════════════════════════
# PROACTIVE ALERT GENERATION (pure)
# ══════════════════════════════════════════════════════════════════════════════

def _generate_proactive_alerts(
    user: dict[str, Any],
    transactions: list[dict[str, Any]],
    category_spending: dict[str, float],
    behavior_patterns: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Produce a list of proactive insight / warning objects.
    Each alert has: type, message, severity ('info'|'warning'|'critical').
    """
    alerts: list[dict[str, Any]] = []
    fp = user.get("financial_profile", {})
    monthly_budget = float(fp.get("monthly_budget", 0.0))
    monthly_income = float(fp.get("monthly_income", 0.0))
    total_expenses = sum(float(t.get("amount", 0.0)) for t in transactions)
    trend = behavior_patterns.get("spending_trend", "stable")

    # 1. Budget breach warning
    if monthly_budget > 0 and total_expenses > monthly_budget:
        excess = total_expenses - monthly_budget
        alerts.append({
            "type": "budget_breach",
            "severity": "critical",
            "message": (
                f"⚠️ You have exceeded your monthly budget of ₹{monthly_budget:,.0f} "
                f"by ₹{excess:,.0f}. Review your spending immediately."
            ),
        })
    elif monthly_budget > 0 and total_expenses > 0.8 * monthly_budget:
        alerts.append({
            "type": "budget_warning",
            "severity": "warning",
            "message": (
                f"⚡ You've used {total_expenses / monthly_budget * 100:.0f}% of your "
                f"monthly budget (₹{total_expenses:,.0f} / ₹{monthly_budget:,.0f})."
            ),
        })

    # 2. Spending trend alert
    if trend == "increasing":
        alerts.append({
            "type": "spending_trend",
            "severity": "warning",
            "message": "📈 Your spending is trending upward. Consider reviewing recent purchases.",
        })

    # 3. Category-specific insights
    food_spend = category_spending.get("food", 0.0)
    if food_spend > 3000:
        potential_saving = food_spend * 0.3
        alerts.append({
            "type": "savings_opportunity",
            "severity": "info",
            "message": (
                f"💡 You've spent ₹{food_spend:,.0f} on food. "
                f"Reducing by 30% could save you ₹{potential_saving:,.0f}/month."
            ),
        })

    entertainment_spend = category_spending.get("entertainment", 0.0)
    if entertainment_spend > 5000:
        alerts.append({
            "type": "category_spike",
            "severity": "warning",
            "message": (
                f"⚠️ Entertainment spending at ₹{entertainment_spend:,.0f} "
                "is higher than usual. Consider setting a category limit."
            ),
        })

    # 4. Savings rate alert
    if monthly_income > 0:
        savings_rate = (monthly_income - total_expenses) / monthly_income * 100
        if savings_rate < 20:
            alerts.append({
                "type": "savings_rate",
                "severity": "warning",
                "message": (
                    f"💡 Your current savings rate is {savings_rate:.1f}%. "
                    "Financial experts recommend saving at least 20% of income."
                ),
            })

    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# FULL MEMORY REBUILD
# ══════════════════════════════════════════════════════════════════════════════

def _rebuild_memory(user: dict[str, Any], user_transactions: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Recompute the complete memory block for a user from scratch.
    Called after every transaction write so memory stays accurate.
    """
    category_spending = _compute_category_spending(user_transactions)
    behavior_patterns = _compute_behavior_patterns(user_transactions)
    monthly_summary = _compute_monthly_summary(user, user_transactions)
    proactive_alerts = _generate_proactive_alerts(
        user, user_transactions, category_spending, behavior_patterns
    )

    return {
        "user_id": user["id"],
        "transactions": user_transactions,
        "monthly_summary": monthly_summary,
        "category_spending": category_spending,
        "behavior_patterns": behavior_patterns,
        "proactive_alerts": proactive_alerts,
    }


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC ASYNC API
# ══════════════════════════════════════════════════════════════════════════════

async def load_user_memory(user_id: str) -> dict[str, Any]:
    """
    Return the memory block for *user_id*.

    Cache hit: returns in-process dict (sub-ms).
    Cache miss: reads JSON from disk, rebuilds memory, stores in cache.

    Returns an empty-safe fallback dict if the user doesn't exist.
    """
    async with _CACHE_LOCK:
        if user_id in _USER_CACHE:
            logger.debug("[UserService] Cache hit for user=%s", user_id)
            return _USER_CACHE[user_id].get("memory", _empty_memory(user_id))

        users = _read_users()
        user = next((u for u in users if u["id"] == user_id), None)

        if user is None:
            logger.warning("[UserService] User '%s' not found — returning empty memory.", user_id)
            return _empty_memory(user_id)

        # If memory block is stale / missing, rebuild it from transactions
        all_txs = _read_transactions()
        user_txs = [t for t in all_txs if t.get("user_id") == user_id]

        memory = _rebuild_memory(user, user_txs)
        user["memory"] = memory

        _USER_CACHE[user_id] = user
        logger.info("[UserService] Loaded & cached memory for user=%s (%d txs)", user_id, len(user_txs))
        return memory


async def get_user_profile(user_id: str) -> dict[str, Any]:
    """Return the full user dict (profile + memory).  Uses cache."""
    async with _CACHE_LOCK:
        if user_id in _USER_CACHE:
            return _USER_CACHE[user_id]

    # Trigger memory load (which populates cache)
    await load_user_memory(user_id)

    async with _CACHE_LOCK:
        user = _USER_CACHE.get(user_id, {})
    return user


async def create_user(username: str, password_plain: str) -> dict[str, Any] | None:
    """Create a new user with hashed password."""
    async with _CACHE_LOCK:
        users = _read_users()
        if any(u.get("username") == username for u in users):
            return None # already exists
        
        user_id = f"u_{uuid.uuid4().hex[:6]}"
        new_user = {
            "id": user_id,
            "username": username,
            "password_hash": get_password_hash(password_plain),
            "financial_profile": {
                "monthly_income": 0.0,
                "monthly_budget": 0.0,
                "monthly_spent": 0.0,
                "risk_tolerance": "moderate"
            }
        }
        users.append(new_user)
        _write_users(users)
        _USER_CACHE[user_id] = new_user
        return new_user


async def authenticate_user(username: str, password_plain: str) -> dict[str, Any] | None:
    """Check credentials."""
    users = _read_users()
    user = next((u for u in users if u.get("username") == username), None)
    if not user:
        return None
    
    if verify_password(password_plain, user.get("password_hash", "")):
        return user
    return None


async def update_user_profile(user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    """Update profile during onboarding. Accepts any financial_profile field including city."""
    async with _CACHE_LOCK:
        users = _read_users()
        user_idx = next((i for i, u in enumerate(users) if u["id"] == user_id), None)
        if user_idx is None:
            return None

        user = users[user_idx]
        fp = user.setdefault("financial_profile", {})

        # Known top-level profile keys mapped to financial_profile
        _FP_KEYS = {
            "monthly_income", "monthly_budget", "monthly_spent",
            "city", "monthly_spend", "risk_tolerance",
        }
        for key, val in updates.items():
            if key in _FP_KEYS:
                fp[key] = val
            elif key in fp:
                fp[key] = val

        user["financial_profile"] = fp
        users[user_idx] = user
        _write_users(users)
        _USER_CACHE[user_id] = user

        # Rebuild memory so savings/budget calculations use new values
        user_txs = [t for t in _read_transactions() if t.get("user_id") == user_id]
        memory = _rebuild_memory(user, user_txs)
        user["memory"] = memory
        _USER_CACHE[user_id] = user

        return user


async def add_transaction(user_id: str, transaction: dict[str, Any]) -> dict[str, Any]:
    """
    Persist a new transaction and refresh the user's memory in-place.

    - Assigns a unique tx_id if missing
    - Appends to transactions.json
    - Rebuilds and persists user memory
    - Invalidates cache so next read is fresh

    Returns the newly added transaction dict.
    """
    # Ensure transaction has required fields
    tx = {
        "id": transaction.get("id") or f"tx_{uuid.uuid4().hex[:8]}",
        "user_id": user_id,
        "type": transaction.get("type", "purchase"),
        "category": transaction.get("category", "shopping"),
        "merchant": transaction.get("merchant", "Unknown"),
        "description": transaction.get("description", ""),
        "amount": float(transaction.get("amount", 0.0)),
        "currency": transaction.get("currency", "INR"),
        "timestamp": transaction.get("timestamp") or datetime.now(timezone.utc).isoformat(),
    }
    # optional fields
    for opt in ("symbol", "quantity", "price", "hour", "day_of_week"):
        if opt in transaction:
            tx[opt] = transaction[opt]

    async with _CACHE_LOCK:
        # Write to transactions.json
        all_txs = _read_transactions()
        all_txs.append(tx)
        _write_transactions(all_txs)

        # Rebuild user memory
        users = _read_users()
        user_idx = next((i for i, u in enumerate(users) if u["id"] == user_id), None)

        if user_idx is None:
            logger.error("[UserService] add_transaction: user '%s' not found.", user_id)
            return tx

        user = users[user_idx]
        user_txs = [t for t in all_txs if t.get("user_id") == user_id]
        memory = _rebuild_memory(user, user_txs)

        # Also update financial_profile.monthly_spent
        user["financial_profile"]["monthly_spent"] = memory["monthly_summary"]["expenses"]
        user["memory"] = memory
        users[user_idx] = user

        _write_users(users)

        # Invalidate cache so next load picks up fresh data
        _USER_CACHE[user_id] = user

    logger.info("[UserService] Transaction %s added for user=%s | amount=INR %.2f", tx["id"], user_id, tx["amount"])
    return tx


async def get_personalization_context(user_id: str, current_category: str | None = None) -> str:
    """
    Return a compact natural-language personalization block for use in LLM prompts.

    This is injected into agent system prompts so the LLM can produce
    habit-aware, personalized responses without extra API calls.
    """
    try:
        memory = await load_user_memory(user_id)
        bp = memory.get("behavior_patterns", {})
        cat_spend = memory.get("category_spending", {})
        summary = memory.get("monthly_summary", {})
        alerts = memory.get("proactive_alerts", [])

        avg_tx = bp.get("avg_transaction", 0.0)
        trend = bp.get("spending_trend", "stable")
        freq_cats = bp.get("frequent_categories", [])
        income = summary.get("income", 0.0)
        expenses = summary.get("expenses", 0.0)
        savings_rate = ((income - expenses) / income * 100) if income else 0

        lines = [
            f"USER BEHAVIOR CONTEXT (user_id={user_id}):",
            f"- Avg transaction: ₹{avg_tx:,.0f}",
            f"- Spending trend: {trend}",
            f"- Top categories: {', '.join(freq_cats) if freq_cats else 'N/A'}",
            f"- Monthly income: ₹{income:,.0f} | expenses: ₹{expenses:,.0f} | savings rate: {savings_rate:.1f}%",
        ]

        if current_category and current_category in cat_spend:
            cat_total = cat_spend[current_category]
            lines.append(
                f"- Total spent on '{current_category}' this period: ₹{cat_total:,.0f}"
            )

        if alerts:
            lines.append("ACTIVE ALERTS:")
            for a in alerts[:3]:   # cap at 3 so prompt stays compact
                lines.append(f"  {a['message']}")

        return "\n".join(lines)

    except Exception as exc:
        logger.warning("[UserService] get_personalization_context failed: %s", exc)
        return f"User behavior data unavailable for user_id={user_id}. Apply generic financial analysis."


async def get_proactive_insights(user_id: str) -> list[dict[str, Any]]:
    """Return the current list of proactive alerts for a user (from cached memory)."""
    memory = await load_user_memory(user_id)
    return memory.get("proactive_alerts", [])


async def invalidate_user_cache(user_id: str) -> None:
    """Force-evict a specific user from the runtime cache."""
    async with _CACHE_LOCK:
        _USER_CACHE.pop(user_id, None)
        logger.debug("[UserService] Cache invalidated for user=%s", user_id)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _empty_memory(user_id: str) -> dict[str, Any]:
    """Return a safe empty memory struct (never crash on missing user)."""
    return {
        "user_id": user_id,
        "transactions": [],
        "monthly_summary": {"income": 0.0, "expenses": 0.0},
        "category_spending": {cat: 0.0 for cat in KNOWN_CATEGORIES},
        "behavior_patterns": {
            "avg_transaction": 0.0,
            "frequent_categories": [],
            "spending_trend": "stable",
            "last_computed_at": datetime.now(timezone.utc).isoformat(),
            "total_transactions": 0,
            "weekly_avg_spend": 0.0,
            "largest_transaction": 0.0,
            "smallest_transaction": 0.0,
        },
        "proactive_alerts": [],
    }
