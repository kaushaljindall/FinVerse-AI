"""
api/routes/finance.py

Financial insight routes:
  GET  /finance/cities               — list supported cities
  GET  /finance/city-cost?city=      — cost of living for a city
  POST /finance/baseline             — compute financial baseline
  GET  /finance/profile-insights     — full financial profile for current user
  GET  /finance/spending-graph       — monthly spending time series
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional

from core.auth import decode_access_token
from services.city_service import get_city_cost, compute_financial_baseline, list_cities
from services.user_service import get_user_profile, load_user_memory
from core.logger import get_logger
import json
from pathlib import Path
from core.config import settings
from collections import defaultdict

router = APIRouter(prefix="/finance", tags=["Finance"])
logger = get_logger(__name__)
security = HTTPBearer()


async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    token = credentials.credentials
    payload = decode_access_token(token)
    if payload is None or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload["user_id"]


class BaselineRequest(BaseModel):
    monthly_income: float
    monthly_spend: float
    city: str


@router.get("/cities")
async def list_supported_cities():
    """Return all cities supported by the cost-of-living engine."""
    return {"cities": list_cities()}


@router.get("/city-cost")
async def city_cost(city: str = Query(..., description="City name e.g. mumbai, delhi")):
    """Return cost of living breakdown for a given city."""
    data = get_city_cost(city)
    return data


@router.post("/baseline")
async def financial_baseline(req: BaselineRequest):
    """Compute financial baseline: safe limit, savings target, health score."""
    try:
        result = compute_financial_baseline(
            monthly_income=req.monthly_income,
            monthly_spend=req.monthly_spend,
            city=req.city,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profile-insights")
async def profile_insights(user_id: str = Depends(get_current_user_id)):
    """
    Return full financial profile insights for the authenticated user.
    Includes income/expense breakdown, city comparison, spending health.
    """
    try:
        profile = await get_user_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")

        memory = await load_user_memory(user_id)
        fp = profile.get("financial_profile", {})
        monthly_income = fp.get("monthly_income", 0)
        monthly_budget = fp.get("monthly_budget", 0)
        city = fp.get("city", "bengaluru")

        summary = memory.get("monthly_summary", {})
        monthly_expenses = summary.get("expenses", 0)
        category_spending = memory.get("category_spending", {})
        behavior = memory.get("behavior_patterns", {})

        # Compute baseline
        baseline = compute_financial_baseline(monthly_income, monthly_expenses or monthly_budget, city)

        return {
            "user_id": user_id,
            "monthly_income": monthly_income,
            "monthly_expenses": monthly_expenses,
            "monthly_budget": monthly_budget,
            "city": city,
            "baseline": baseline,
            "category_spending": category_spending,
            "behavior": behavior,
            "is_overspending": baseline["is_overspending"],
            "overspend_pct": baseline["overspend_pct"],
            "health_score": baseline["health_score"],
            "status": baseline["status"],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("[Finance] profile-insights error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/spending-graph")
async def spending_graph(user_id: str = Depends(get_current_user_id)):
    """
    Return monthly spending time series grouped by category.
    Used to render the monthly spending area chart on Dashboard.
    """
    try:
        tx_file = settings.DATA_DIR / "transactions.json"
        if not tx_file.exists():
            return {"months": [], "series": {}}

        all_txs = json.loads(tx_file.read_text(encoding="utf-8"))
        user_txs = [t for t in all_txs if t.get("user_id") == user_id]

        # Group by month + category
        monthly: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        categories: set[str] = set()

        for tx in user_txs:
            ts = tx.get("timestamp", "")
            if not ts:
                continue
            try:
                month_key = ts[:7]  # "2025-04"
            except Exception:
                continue
            cat = tx.get("category", "misc")
            amount = float(tx.get("amount", 0))
            monthly[month_key][cat] += amount
            categories.add(cat)

        # Build sorted months list
        sorted_months = sorted(monthly.keys())

        # Build per-category series
        series: dict[str, list[float]] = {}
        for cat in sorted(categories):
            series[cat] = [round(monthly[m].get(cat, 0), 2) for m in sorted_months]

        # Total per month
        totals = [round(sum(monthly[m].values()), 2) for m in sorted_months]

        return {
            "months": sorted_months,
            "totals": totals,
            "series": series,
            "categories": sorted(categories),
        }
    except Exception as e:
        logger.exception("[Finance] spending-graph error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
