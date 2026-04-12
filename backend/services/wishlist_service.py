"""
services/wishlist_service.py

Future Purchases / Wishlist management.
Stores items the user wants to buy later (when budget allows).
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)

_WISHLIST_FILE = settings.DATA_DIR / "wishlist.json"


def _load_wishlist() -> list[dict]:
    if not _WISHLIST_FILE.exists():
        _WISHLIST_FILE.write_text("[]", encoding="utf-8")
    try:
        return json.loads(_WISHLIST_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_wishlist(items: list[dict]) -> None:
    _WISHLIST_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


async def add_wishlist_item(
    user_id: str,
    item_name: str,
    expected_price: float,
    target_date: Optional[str] = None,
    reason: Optional[str] = None,
    platform: Optional[str] = None,
    query: Optional[str] = None,
) -> dict:
    """Add a future purchase item for the user."""
    items = _load_wishlist()
    now = datetime.now(timezone.utc).isoformat()

    item: dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "item_name": item_name,
        "expected_price": expected_price,
        "target_date": target_date or "",
        "reason": reason or "",
        "platform": platform or "",
        "query": query or item_name,
        "status": "pending",
        "created_at": now,
        "updated_at": now,
    }

    items.append(item)
    _save_wishlist(items)
    logger.info("[Wishlist] Added item '%s' for user %s", item_name, user_id)
    return item


async def get_user_wishlist(user_id: str) -> list[dict]:
    """Get all wishlist items for a user, newest first."""
    items = _load_wishlist()
    user_items = [i for i in items if i.get("user_id") == user_id]
    return sorted(user_items, key=lambda x: x.get("created_at", ""), reverse=True)


async def update_wishlist_item(user_id: str, item_id: str, updates: dict) -> Optional[dict]:
    """Update a wishlist item status or details."""
    items = _load_wishlist()
    for i, item in enumerate(items):
        if item.get("id") == item_id and item.get("user_id") == user_id:
            items[i] = {**item, **updates, "updated_at": datetime.now(timezone.utc).isoformat()}
            _save_wishlist(items)
            return items[i]
    return None


async def delete_wishlist_item(user_id: str, item_id: str) -> bool:
    """Remove a wishlist item."""
    items = _load_wishlist()
    original_len = len(items)
    items = [i for i in items if not (i.get("id") == item_id and i.get("user_id") == user_id)]
    if len(items) < original_len:
        _save_wishlist(items)
        return True
    return False
