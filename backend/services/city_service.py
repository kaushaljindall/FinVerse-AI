"""
services/city_service.py

Cost of Living engine for Indian cities.
Returns average monthly spend by category + tier classification.
"""

from __future__ import annotations
from typing import Optional

# ── Seeded cost data (INR/month averages per person) ─────────────────────────
CITY_DATA: dict[str, dict] = {
    "mumbai": {
        "display": "Mumbai", "tier": 1,
        "rent": 22000, "food": 8000, "transport": 4500, "misc": 6000,
        "description": "India's financial capital — high cost of living"
    },
    "delhi": {
        "display": "Delhi NCR", "tier": 1,
        "rent": 18000, "food": 7000, "transport": 4000, "misc": 5500,
        "description": "Capital region with moderate-to-high living costs"
    },
    "bengaluru": {
        "display": "Bengaluru", "tier": 1,
        "rent": 20000, "food": 7500, "transport": 4000, "misc": 6000,
        "description": "India's Silicon Valley — tech hub, high rents"
    },
    "hyderabad": {
        "display": "Hyderabad", "tier": 1,
        "rent": 14000, "food": 6500, "transport": 3500, "misc": 5000,
        "description": "Growing IT city with moderate costs"
    },
    "pune": {
        "display": "Pune", "tier": 1,
        "rent": 14000, "food": 6000, "transport": 3000, "misc": 4500,
        "description": "Educational and IT hub with balanced costs"
    },
    "chennai": {
        "display": "Chennai", "tier": 1,
        "rent": 13000, "food": 6000, "transport": 3000, "misc": 4500,
        "description": "Southern metro with moderate living costs"
    },
    "kolkata": {
        "display": "Kolkata", "tier": 1,
        "rent": 10000, "food": 5500, "transport": 2500, "misc": 4000,
        "description": "Cultural capital with lower cost of living"
    },
    "ahmedabad": {
        "display": "Ahmedabad", "tier": 2,
        "rent": 9000, "food": 5000, "transport": 2500, "misc": 3500,
        "description": "Tier-2 city with affordable living"
    },
    "jaipur": {
        "display": "Jaipur", "tier": 2,
        "rent": 8000, "food": 4500, "transport": 2000, "misc": 3000,
        "description": "Pink City with moderate cost of living"
    },
    "indore": {
        "display": "Indore", "tier": 2,
        "rent": 7000, "food": 4000, "transport": 1800, "misc": 2800,
        "description": "Clean city index winner, affordable lifestyle"
    },
    "lucknow": {
        "display": "Lucknow", "tier": 2,
        "rent": 7500, "food": 4200, "transport": 1800, "misc": 2800,
        "description": "State capital with reasonable living costs"
    },
    "chandigarh": {
        "display": "Chandigarh", "tier": 2,
        "rent": 9000, "food": 5000, "transport": 2000, "misc": 3500,
        "description": "Planned city with good quality of life"
    },
    "bhopal": {
        "display": "Bhopal", "tier": 3,
        "rent": 6000, "food": 3500, "transport": 1500, "misc": 2500,
        "description": "City of Lakes with low cost of living"
    },
    "nagpur": {
        "display": "Nagpur", "tier": 3,
        "rent": 6500, "food": 3800, "transport": 1500, "misc": 2600,
        "description": "Orange City with affordable lifestyle"
    },
    "surat": {
        "display": "Surat", "tier": 2,
        "rent": 8000, "food": 4500, "transport": 1800, "misc": 3000,
        "description": "Diamond city with growing economy"
    },
    "visakhapatnam": {
        "display": "Visakhapatnam", "tier": 2,
        "rent": 8000, "food": 4500, "transport": 2000, "misc": 3000,
        "description": "Port city with moderate living costs"
    },
    "coimbatore": {
        "display": "Coimbatore", "tier": 2,
        "rent": 7500, "food": 4500, "transport": 1800, "misc": 3000,
        "description": "Manchester of South India, affordable costs"
    },
    "kochi": {
        "display": "Kochi", "tier": 2,
        "rent": 10000, "food": 5500, "transport": 2500, "misc": 4000,
        "description": "Kerala's commercial capital, moderate costs"
    },
}

# Default tier-2 estimate for unknown cities
_TIER2_DEFAULT = {
    "display": "Your City", "tier": 2,
    "rent": 8000, "food": 4500, "transport": 2000, "misc": 3000,
    "description": "Estimated Tier-2 average for your city"
}


def get_city_cost(city: str) -> dict:
    """Return cost breakdown for a given city name (case-insensitive fuzzy match)."""
    key = city.lower().strip()
    # Direct match
    if key in CITY_DATA:
        return _build_response(key, CITY_DATA[key])
    # Partial match
    for city_key, data in CITY_DATA.items():
        if key in city_key or city_key in key:
            return _build_response(city_key, data)
    # Fallback
    default = _TIER2_DEFAULT.copy()
    default["display"] = city.title()
    return _build_response(key, default)


def _build_response(key: str, data: dict) -> dict:
    total = data["rent"] + data["food"] + data["transport"] + data["misc"]
    return {
        "city_key": key,
        "city_name": data["display"],
        "tier": data["tier"],
        "description": data.get("description", ""),
        "categories": {
            "rent": data["rent"],
            "food": data["food"],
            "transport": data["transport"],
            "misc": data["misc"],
        },
        "total_monthly_cost": total,
    }


def compute_financial_baseline(
    monthly_income: float,
    monthly_spend: float,
    city: str
) -> dict:
    """
    Compute safe spending limit, recommended savings, and disposable income.
    
    Uses the 50-30-20 rule adjusted for city cost of living.
    - 50% needs (cost of living)
    - 30% wants (safe spending)
    - 20% savings (recommended floor)
    """
    city_data = get_city_cost(city)
    city_cost = city_data["total_monthly_cost"]

    # Savings: max(20% of income, 10% of income as floor)
    recommended_savings = round(monthly_income * 0.20)
    safe_spending_limit = round(monthly_income - city_cost - recommended_savings)
    disposable_income = round(monthly_income - monthly_spend)

    # Overspend analysis
    safe_total = city_cost + safe_spending_limit + recommended_savings
    overspend_pct = round(((monthly_spend - safe_spending_limit) / safe_spending_limit) * 100, 1) if safe_spending_limit > 0 else 0
    is_overspending = monthly_spend > safe_spending_limit

    # Budget health score (0-100)
    if monthly_spend <= safe_spending_limit * 0.8:
        health_score = 90
        status = "excellent"
    elif monthly_spend <= safe_spending_limit:
        health_score = 70
        status = "safe"
    elif monthly_spend <= safe_spending_limit * 1.15:
        health_score = 50
        status = "caution"
    else:
        health_score = max(10, 40 - int(overspend_pct))
        status = "at_risk"

    return {
        "monthly_income": monthly_income,
        "monthly_spend": monthly_spend,
        "city_cost": city_cost,
        "city_data": city_data,
        "recommended_savings": recommended_savings,
        "safe_spending_limit": safe_spending_limit,
        "disposable_income": disposable_income,
        "is_overspending": is_overspending,
        "overspend_pct": overspend_pct,
        "health_score": health_score,
        "status": status,
        "savings_target_months": {
            "3_months_emergency": recommended_savings * 3,
            "6_months_emergency": recommended_savings * 6,
        }
    }


def list_cities() -> list[dict]:
    """Return all supported cities for dropdown."""
    return [
        {"key": k, "name": v["display"], "tier": v["tier"]}
        for k, v in sorted(CITY_DATA.items(), key=lambda x: (x[1]["tier"], x[0]))
    ]
