"""
tools/search/tavily.py

Real Tavily search integration — no mock data.

Returns structured SearchResult objects that are consistent regardless
of which backend ultimately provides the data.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)


# ── Canonical result schema ────────────────────────────────────────────────

@dataclass
class SearchResult:
    title:   str
    url:     str
    snippet: str
    score:   float = 0.0
    source:  str   = "tavily"

    def to_dict(self) -> dict:
        return {
            "title":   self.title,
            "url":     self.url,
            "snippet": self.snippet,
            "score":   round(self.score, 3),
            "source":  self.source,
        }


@dataclass
class SearchResponse:
    query:   str
    results: list[SearchResult] = field(default_factory=list)
    error:   str | None = None

    @property
    def success(self) -> bool:
        return self.error is None and len(self.results) > 0

    def to_dict(self) -> dict:
        return {
            "query":   self.query,
            "results": [r.to_dict() for r in self.results],
            "error":   self.error,
            "count":   len(self.results),
        }


# ── Tavily client (lazy singleton) ─────────────────────────────────────────

_client = None

def _get_client():
    global _client
    if _client is None:
        from tavily import AsyncTavilyClient  # type: ignore[import-untyped]
        _client = AsyncTavilyClient(api_key=settings.TAVILY_API_KEY)
    return _client


# ── Core search function ───────────────────────────────────────────────────

async def tavily_search(
    query: str,
    max_results: int | None = None,
    search_depth: str = "advanced",
    timeout: float | None = None,
) -> SearchResponse:
    """
    Execute a real Tavily search and return structured results.

    Args:
        query:        Search query string.
        max_results:  Max results to return (defaults to settings value).
        search_depth: "basic" or "advanced" (advanced = more thorough).
        timeout:      Per-query timeout in seconds.

    Returns:
        SearchResponse with a list of SearchResult objects.
    """
    if not settings.TAVILY_API_KEY:
        logger.error("[Tavily] TAVILY_API_KEY not configured — cannot search.")
        return SearchResponse(
            query=query,
            error="TAVILY_API_KEY is not configured."
        )

    n = max_results or settings.TAVILY_MAX_RESULTS
    t = timeout or settings.SEARCH_TIMEOUT

    logger.info("[Tavily] Searching: '%s' (depth=%s, max=%d)", query, search_depth, n)

    try:
        client = _get_client()
        raw: dict[str, Any] = await asyncio.wait_for(
            client.search(
                query=query,
                max_results=n,
                search_depth=search_depth,
                include_answer=False,
                include_raw_content=False,
            ),
            timeout=t,
        )

        results: list[SearchResult] = []
        for item in raw.get("results", []):
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("content", item.get("snippet", "")),
                score=float(item.get("score", 0.0)),
                source="tavily",
            ))

        logger.info("[Tavily] Returned %d results for '%s'", len(results), query)
        return SearchResponse(query=query, results=results)

    except asyncio.TimeoutError:
        msg = f"Tavily search timed out after {t}s for query='{query}'"
        logger.warning("[Tavily] %s", msg)
        return SearchResponse(query=query, error=msg)

    except Exception as exc:  # noqa: BLE001
        msg = f"Tavily search failed: {exc}"
        logger.error("[Tavily] %s", msg)
        return SearchResponse(query=query, error=msg)


# ── Parallel multi-query search ────────────────────────────────────────────

async def tavily_search_many(
    queries: list[str],
    max_results_per_query: int | None = None,
    timeout: float | None = None,
) -> list[SearchResponse]:
    """
    Execute multiple Tavily searches concurrently, up to SEARCH_MAX_CONCURRENT.

    Args:
        queries:               List of search queries.
        max_results_per_query: Max results per individual query.
        timeout:               Per-query timeout.

    Returns:
        List of SearchResponse objects in the same order as *queries*.
    """
    sem = asyncio.Semaphore(settings.SEARCH_MAX_CONCURRENT)

    async def _bounded_search(q: str) -> SearchResponse:
        async with sem:
            return await tavily_search(q, max_results=max_results_per_query, timeout=timeout)

    tasks = [_bounded_search(q) for q in queries]
    return await asyncio.gather(*tasks)
