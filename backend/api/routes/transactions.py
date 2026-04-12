"""
api/routes/transactions.py

POST /transactions/add  — Add a new transaction for a user.

This endpoint:
  1. Validates the incoming payload
  2. Calls user_service.add_transaction (which persists + rebuilds memory)
  3. Returns the saved transaction + updated behavior summary

This is the gateway for external systems to push transaction data into
FinVerse AI's memory layer.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from core.logger import get_logger
from services.user_service import add_transaction, load_user_memory, get_proactive_insights

router = APIRouter(prefix="/transactions", tags=["Transactions"])
logger = get_logger(__name__)


# ── Pydantic models ───────────────────────────────────────────────────────────

class TransactionRequest(BaseModel):
    user_id: str = Field(..., description="ID of the user making the transaction")
    type: str = Field(default="purchase", description="Transaction type: purchase, buy, sell, etc.")
    category: str = Field(..., description="Spending category (food, travel, stocks, etc.)")
    merchant: str = Field(..., description="Merchant or platform name")
    amount: float = Field(..., gt=0, description="Transaction amount in INR")
    currency: str = Field(default="INR")
    description: Optional[str] = Field(default="", description="Optional description")
    timestamp: Optional[str] = Field(default=None, description="ISO 8601 timestamp (defaults to now)")

    # Optional stock/crypto fields
    symbol: Optional[str] = None
    quantity: Optional[float] = None
    price: Optional[float] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return v.lower().strip()

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        return v.lower().strip()


class TransactionResponse(BaseModel):
    success: bool
    transaction: dict[str, Any]
    updated_memory_summary: dict[str, Any]
    proactive_alerts: list[dict[str, Any]]
    message: str


# ── Route handlers ────────────────────────────────────────────────────────────

@router.post(
    "/add",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new transaction and update user memory",
)
async def add_transaction_endpoint(body: TransactionRequest) -> TransactionResponse:
    """
    Add a new financial transaction for a user.

    - Persists the transaction to transactions.json
    - Rebuilds the user's behavior patterns and memory
    - Returns the saved transaction + updated memory summary + any new alerts

    This endpoint is idempotent for the same transaction ID.
    """
    logger.info(
        "[TransactionsAPI] New transaction | user=%s | category=%s | amount=%.2f",
        body.user_id, body.category, body.amount,
    )

    try:
        tx_payload = body.model_dump(exclude_none=True)
        
        from services.event_service import stream_transaction_event, stream_proactive_alert, manager
        # Pre-stream: New transaction detected
        await manager.send_personal_message({
            "event": "action",
            "agent": "behavior",
            "message": f"⚡ New transaction detected: {body.merchant} (₹{body.amount})",
            "is_proactive": True
        }, body.user_id)
        
        await manager.send_personal_message({
            "event": "thinking",
            "agent": "behavior",
            "message": "📊 Analyzing impact...",
            "is_proactive": True
        }, body.user_id)
        
        saved_tx = await add_transaction(body.user_id, tx_payload)

        # Fetch updated memory to include in response
        memory = await load_user_memory(body.user_id)
        proactive_alerts = await get_proactive_insights(body.user_id)

        # Stream new alerts
        for alert in proactive_alerts:
            await stream_proactive_alert(body.user_id, alert)

        bp = memory.get("behavior_patterns", {})
        summary = memory.get("monthly_summary", {})

        return TransactionResponse(
            success=True,
            transaction=saved_tx,
            updated_memory_summary={
                "monthly_expenses": summary.get("expenses", 0.0),
                "monthly_income": summary.get("income", 0.0),
                "avg_transaction": bp.get("avg_transaction", 0.0),
                "spending_trend": bp.get("spending_trend", "stable"),
                "frequent_categories": bp.get("frequent_categories", []),
                "total_transactions": bp.get("total_transactions", 0),
            },
            proactive_alerts=proactive_alerts,
            message=f"Transaction recorded and memory updated for user '{body.user_id}'.",
        )

    except Exception as exc:
        logger.exception("[TransactionsAPI] Error adding transaction: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add transaction: {exc}",
        )


@router.get(
    "/memory/{user_id}",
    summary="Get current user memory and behavior summary",
)
async def get_user_memory_endpoint(user_id: str) -> dict[str, Any]:
    """
    Retrieve the current memory block for a user.

    Returns:
      - monthly_summary (income, expenses)
      - category_spending breakdown
      - behavior_patterns (trend, avg, frequent categories)
      - proactive_alerts
    """
    try:
        memory = await load_user_memory(user_id)
        proactive_alerts = await get_proactive_insights(user_id)
        return {
            "user_id": user_id,
            "monthly_summary": memory.get("monthly_summary", {}),
            "category_spending": memory.get("category_spending", {}),
            "behavior_patterns": memory.get("behavior_patterns", {}),
            "proactive_alerts": proactive_alerts,
        }
    except Exception as exc:
        logger.exception("[TransactionsAPI] Error fetching memory for %s: %s", user_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load user memory: {exc}",
        )
