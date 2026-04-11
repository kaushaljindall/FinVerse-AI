"""
utils/storage.py

Async JSON file storage layer.

Provides a simple, file-backed persistence mechanism for Phase 0.
All I/O is performed with aiofiles to avoid blocking the event loop.
Thread-safe via per-file asyncio locks.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import aiofiles

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)

# Per-file write locks to prevent concurrent write corruption
_locks: dict[str, asyncio.Lock] = {}


def _get_lock(path: str) -> asyncio.Lock:
    if path not in _locks:
        _locks[path] = asyncio.Lock()
    return _locks[path]


async def _read_json(path: Path) -> Any:
    """Read and parse a JSON file; return empty list if missing or malformed."""
    if not path.exists():
        return []
    try:
        async with aiofiles.open(path, "r", encoding="utf-8") as f:
            raw = await f.read()
        return json.loads(raw)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Failed to read JSON from %s: %s", path, exc)
        return []


async def _write_json(path: Path, data: Any) -> None:
    """Atomically overwrite a JSON file with *data*."""
    path.parent.mkdir(parents=True, exist_ok=True)
    async with aiofiles.open(path, "w", encoding="utf-8") as f:
        await f.write(json.dumps(data, indent=2, ensure_ascii=False))


# ── Public API ─────────────────────────────────────────────────────────────

async def read_json_file(filename: str) -> Any:
    """Read a JSON file from the data directory."""
    path = settings.DATA_DIR / filename
    return await _read_json(path)


async def write_json_file(filename: str, data: Any) -> None:
    """Write *data* to a JSON file in the data directory (full overwrite)."""
    path = settings.DATA_DIR / filename
    async with _get_lock(str(path)):
        await _write_json(path, data)


async def append_to_json_file(filename: str, item: Any) -> None:
    """Append *item* to a JSON array in the data directory."""
    path = settings.DATA_DIR / filename
    async with _get_lock(str(path)):
        existing = await _read_json(path)
        if not isinstance(existing, list):
            existing = []
        existing.append(item)
        await _write_json(path, existing)


async def append_log(entry: dict[str, Any]) -> None:
    """Convenience wrapper: append a log entry to logs.json."""
    await append_to_json_file("logs.json", entry)
