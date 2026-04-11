"""
utils/retry.py

Standalone async retry decorator and helper.

Separate from tools/fallback.py: this module handles transient failures
on a *single* callable via configurable backoff, while fallback.py handles
cascading through alternative implementations.
"""

from __future__ import annotations

import asyncio
import functools
import logging
from collections.abc import Callable
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


async def async_retry(
    fn: Callable,
    *args,
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs,
) -> Any:
    """
    Retry *fn* up to *max_attempts* times on transient failures.

    Args:
        fn:             Async callable to retry.
        *args:          Positional arguments for *fn*.
        max_attempts:   Maximum number of attempts (including the first).
        delay:          Initial delay (seconds) between attempts.
        backoff_factor: Multiplier applied to delay after each failure.
        exceptions:     Exception types that trigger a retry.
        **kwargs:       Keyword arguments for *fn*.

    Returns:
        Result of *fn* on success.

    Raises:
        The last exception if all attempts fail.
    """
    last_exc: Exception | None = None
    wait = delay

    for attempt in range(1, max_attempts + 1):
        try:
            return await fn(*args, **kwargs)
        except exceptions as exc:
            last_exc = exc
            if attempt < max_attempts:
                logger.warning(
                    "[Retry] Attempt %d/%d failed for '%s': %s. Retrying in %.1fs…",
                    attempt, max_attempts, getattr(fn, "__name__", fn), exc, wait,
                )
                await asyncio.sleep(wait)
                wait *= backoff_factor
            else:
                logger.error(
                    "[Retry] All %d attempts failed for '%s': %s",
                    max_attempts, getattr(fn, "__name__", fn), exc,
                )

    raise last_exc  # type: ignore[misc]


def retryable(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable:
    """
    Decorator version of async_retry.

    Example:
        @retryable(max_attempts=3, delay=0.5)
        async def fetch_market_data(symbol: str) -> dict: ...
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            return await async_retry(
                fn, *args,
                max_attempts=max_attempts,
                delay=delay,
                backoff_factor=backoff_factor,
                exceptions=exceptions,
                **kwargs,
            )
        return wrapper

    return decorator
