"""
tools/fallback.py

Generic async fallback/retry handler.

Supports a chain of fallback callables:
    primary → fallback_1 → fallback_2 → ... → give_up

Designed to wrap:
    PinchTab  →  Playwright  →  Tavily  (Phase 1+)

Usage:
    result = await with_fallback(
        primary=pinchtab_search,
        fallbacks=[playwright_search, tavily_search],
        args=(query,),
        max_retries=2,
        delay=1.0,
    )
"""

from __future__ import annotations

import asyncio
import functools
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from core.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")

AsyncCallable = Callable[..., Coroutine[Any, Any, T]]


class FallbackExhausted(Exception):
    """Raised when all callables in the fallback chain have failed."""


async def _attempt(fn: AsyncCallable, args: tuple, kwargs: dict, label: str) -> Any:
    """Invoke *fn* with args/kwargs, logging success or failure."""
    try:
        result = await fn(*args, **kwargs)
        logger.info("[Fallback] '%s' succeeded.", label)
        return result
    except Exception as exc:  # noqa: BLE001
        logger.warning("[Fallback] '%s' failed: %s", label, exc)
        raise


async def with_fallback(
    primary: AsyncCallable,
    fallbacks: list[AsyncCallable] | None = None,
    args: tuple = (),
    kwargs: dict | None = None,
    max_retries: int = 1,
    delay: float = 0.5,
    retry_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Any:
    """
    Execute *primary*, retrying up to *max_retries* times.
    If all retries fail, attempt each callable in *fallbacks* in order.
    If all fallbacks fail, raise FallbackExhausted.

    Args:
        primary:          The preferred async callable.
        fallbacks:        Ordered list of fallback async callables.
        args:             Positional arguments forwarded to every callable.
        kwargs:           Keyword arguments forwarded to every callable.
        max_retries:      How many times to retry *primary* before falling back.
        delay:            Seconds to wait between retries (exponential backoff).
        retry_exceptions: Exception types that trigger a retry.

    Returns:
        Whatever the first successful callable returns.

    Raises:
        FallbackExhausted: If every callable in the chain fails.
    """
    kwargs = kwargs or {}
    fallbacks = fallbacks or []
    chain: list[tuple[AsyncCallable, str]] = [(primary, getattr(primary, "__name__", "primary"))]
    for fb in fallbacks:
        chain.append((fb, getattr(fb, "__name__", "fallback")))

    errors: list[str] = []

    for idx, (fn, label) in enumerate(chain):
        retries = max_retries if idx == 0 else 1  # only retry the primary
        backoff = delay

        for attempt in range(1, retries + 1):
            try:
                return await _attempt(fn, args, kwargs, label)
            except retry_exceptions as exc:
                errors.append(f"{label}[attempt {attempt}]: {exc}")
                if attempt < retries:
                    logger.debug("[Fallback] Retrying '%s' in %.1fs…", label, backoff)
                    await asyncio.sleep(backoff)
                    backoff *= 2  # exponential backoff

    raise FallbackExhausted(
        f"All fallback attempts exhausted. Errors: {'; '.join(errors)}"
    )


# ── Decorator variant ──────────────────────────────────────────────────────

def fallback_to(
    *fallback_fns: AsyncCallable,
    max_retries: int = 1,
    delay: float = 0.5,
) -> Callable:
    """
    Decorator that wraps an async function with automatic fallback.

    Example:
        @fallback_to(playwright_search, tavily_search, max_retries=2)
        async def fetch_data(query: str) -> dict: ...
    """

    def decorator(fn: AsyncCallable) -> AsyncCallable:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            return await with_fallback(
                primary=fn,
                fallbacks=list(fallback_fns),
                args=args,
                kwargs=kwargs,
                max_retries=max_retries,
                delay=delay,
            )
        return wrapper

    return decorator
