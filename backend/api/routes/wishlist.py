"""
api/routes/wishlist.py

Future Purchases / Wishlist API:
  POST   /wishlist/add            — Add a future buy item
  GET    /wishlist/                — Get user's wishlist
  PATCH  /wishlist/{item_id}      — Update item status
  DELETE /wishlist/{item_id}      — Remove item
"""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from core.auth import decode_access_token
from services.wishlist_service import (
    add_wishlist_item, get_user_wishlist, update_wishlist_item, delete_wishlist_item
)
from core.logger import get_logger

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])
logger = get_logger(__name__)
security = HTTPBearer()


async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    token = credentials.credentials
    payload = decode_access_token(token)
    if payload is None or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload["user_id"]


class WishlistAddRequest(BaseModel):
    item_name: str
    expected_price: float
    target_date: Optional[str] = None
    reason: Optional[str] = None
    platform: Optional[str] = None
    query: Optional[str] = None


class WishlistUpdateRequest(BaseModel):
    status: Optional[str] = None      # "pending" | "ready" | "purchased"
    target_date: Optional[str] = None
    expected_price: Optional[float] = None
    notes: Optional[str] = None


@router.post("/add")
async def add_item(req: WishlistAddRequest, user_id: str = Depends(get_current_user_id)):
    """Add a future purchase item to the wishlist."""
    try:
        item = await add_wishlist_item(
            user_id=user_id,
            item_name=req.item_name,
            expected_price=req.expected_price,
            target_date=req.target_date,
            reason=req.reason,
            platform=req.platform,
            query=req.query,
        )
        return {"success": True, "item": item}
    except Exception as e:
        logger.exception("[Wishlist] Error adding item: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def get_wishlist(user_id: str = Depends(get_current_user_id)):
    """Get all wishlist items for the authenticated user."""
    try:
        items = await get_user_wishlist(user_id)
        return {"items": items, "count": len(items)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{item_id}")
async def update_item(item_id: str, req: WishlistUpdateRequest, user_id: str = Depends(get_current_user_id)):
    """Update a wishlist item's status or details."""
    updates = req.model_dump(exclude_none=True)
    item = await update_wishlist_item(user_id, item_id, updates)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"success": True, "item": item}


@router.delete("/{item_id}")
async def delete_item(item_id: str, user_id: str = Depends(get_current_user_id)):
    """Remove a wishlist item."""
    deleted = await delete_wishlist_item(user_id, item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"success": True}
