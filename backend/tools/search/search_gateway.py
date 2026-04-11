"""
tools/search/search_gateway.py

Unified search gateway that implements the full fallback chain:

    Tavily  →  DuckDuckGo Scraper  →  Cached last result

Callers use `search_gateway.search(query)` and never care which
backend actually ran. The gateway streams status to the emitter when
provided so the user sees real-time fallback events.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from typing import TYPE_CHECKING

from core.logger import get_logger
from tools.search.tavily import SearchResponse, tavily_search, tavily_search_many

if TYPE_CHECKING:
    from streaming.emitter import StreamEmitter

logger = get_logger(__name__)

# ── Simple LRU-style cache (in-memory, keyed by query) ─────────────────────
_CACHE_MAX = 50
_cache: OrderedDict[str, SearchResponse] = OrderedDict()


def _cache_get(query: str) -> SearchResponse | None:
    return _cache.get(query)


def _cache_put(query: str, response: SearchResponse) -> None:
    if query in _cache:
        _cache.move_to_end(query)
    _cache[query] = response
    while len(_cache) > _CACHE_MAX:
        _cache.popitem(last=False)


# ── Gateway ────────────────────────────────────────────────────────────────

class SearchGateway:
    """
    Transparent search fallback gateway.

    Chain: Tavily → DuckDuckGo scraper → Cache
    """

    async def search(
        self,
        query: str,
        emitter: "StreamEmitter | None" = None,
        max_results: int | None = None,
        timeout: float | None = None,
    ) -> SearchResponse:
        """
        Search with automatic fallback.

        Args:
            query:       The search query.
            emitter:     Optional StreamEmitter for real-time status updates.
            max_results: Override max results.
            timeout:     Per-backend timeout.

        Returns:
            SearchResponse (may come from cache if all live backends fail).
        """
        # ── 1. Tavily (primary) ────────────────────────────────────────────
        resp = await tavily_search(query, max_results=max_results, timeout=timeout)
        if resp.success:
            _cache_put(query, resp)
            return resp

        logger.warning("[SearchGateway] Tavily failed for '%s': %s — trying scraper", query, resp.error)
        if emitter:
            await emitter.action(
                f"Tavily unavailable — activating web scraper fallback…",
                step="searching",
            )

        # ── 2. DuckDuckGo scraper (fallback) ──────────────────────────────
        try:
            from tools.search.scraper import scraper_search
            resp = await scraper_search(query, max_results=max_results, timeout=timeout)
            if resp.success:
                _cache_put(query, resp)
                return resp
        except Exception as exc:  # noqa: BLE001
            logger.error("[SearchGateway] Scraper also failed: %s", exc)

        logger.warning("[SearchGateway] Scraper failed for '%s' — checking cache", query)
        if emitter:
            await emitter.action(
                "Live search unavailable — checking cache for recent results…",
                step="searching",
            )

        # ── 3. Cache (last resort) ─────────────────────────────────────────
        cached = _cache_get(query)
        if cached:
            logger.info("[SearchGateway] Serving cached result for '%s'", query)
            if emitter:
                await emitter.action(
                    "Serving cached results (live search unavailable).",
                    step="searching",
                )
            return cached

        # ── Total failure ──────────────────────────────────────────────────
        return SearchResponse(
            query=query,
            error="All search backends failed and no cached result available.",
        )

    async def search_many(
        self,
        queries: list[str],
        emitter: "StreamEmitter | None" = None,
        max_results: int | None = None,
        timeout: float | None = None,
    ) -> list[SearchResponse]:
        """
        Run multiple searches concurrently through the gateway.
        Each individual query goes through the full fallback chain.
        """
        tasks = [
            self.search(q, emitter=emitter, max_results=max_results, timeout=timeout)
            for q in queries
        ]
        return await asyncio.gather(*tasks)


# ── Singleton ──────────────────────────────────────────────────────────────
search_gateway = SearchGateway()
