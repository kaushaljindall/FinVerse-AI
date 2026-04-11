"""
utils/helpers.py

General-purpose utility functions.
All helpers must be pure functions (no side effects) and independently testable.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone


# ── Query sanitisation ─────────────────────────────────────────────────────

_WHITESPACE_RE = re.compile(r"\s+")


def sanitise_query(raw: str, max_length: int = 2000) -> str:
    """
    Normalise and trim a user query.

    - Strip leading/trailing whitespace
    - Collapse internal whitespace runs to a single space
    - Truncate to max_length characters
    """
    cleaned = _WHITESPACE_RE.sub(" ", raw.strip())
    return cleaned[:max_length]


# ── ID / time helpers ──────────────────────────────────────────────────────

def new_session_id() -> str:
    """Generate a collision-resistant session identifier."""
    return str(uuid.uuid4())


def utcnow_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


# ── Data helpers ───────────────────────────────────────────────────────────

def safe_get(d: dict, *keys, default=None):
    """
    Safely traverse a nested dict.

    Example:
        safe_get(data, "user", "profile", "name", default="Unknown")
    """
    for key in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d


def chunk_list(lst: list, size: int) -> list[list]:
    """Split *lst* into sub-lists of at most *size* elements."""
    return [lst[i : i + size] for i in range(0, len(lst), size)]
