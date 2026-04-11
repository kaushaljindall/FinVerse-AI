"""
tools/search/scraper.py

BeautifulSoup-based web scraper — fallback search when Tavily is unavailable.

Uses DuckDuckGo HTML interface (no API key required).
Returns the same SearchResponse / SearchResult schema as tavily.py
so the fallback is transparent to callers.

⚠️  This is a best-effort fallback. Rate limits or HTML changes may
    cause it to return zero results; the caller must handle that.
"""

from __future__ import annotations

import asyncio
import re
from urllib.parse import quote_plus

import aiohttp
from bs4 import BeautifulSoup  # type: ignore[import-untyped]

from core.config import settings
from core.logger import get_logger
from tools.search.tavily import SearchResponse, SearchResult

logger = get_logger(__name__)

_DDG_URL = "https://html.duckduckgo.com/html/?q={query}"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


async def scraper_search(
    query: str,
    max_results: int | None = None,
    timeout: float | None = None,
) -> SearchResponse:
    """
    Scrape DuckDuckGo HTML results as a search fallback.

    Args:
        query:       Search query string.
        max_results: Maximum number of results to return.
        timeout:     HTTP request timeout in seconds.

    Returns:
        SearchResponse compatible with Tavily schema.
    """
    n = max_results or settings.TAVILY_MAX_RESULTS
    t = timeout or settings.SEARCH_TIMEOUT
    url = _DDG_URL.format(query=quote_plus(query))

    logger.info("[Scraper] Fallback search via DuckDuckGo: '%s'", query)

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                headers=_HEADERS,
                timeout=aiohttp.ClientTimeout(total=t),
                ssl=False,
            ) as resp:
                if resp.status != 200:
                    return SearchResponse(
                        query=query,
                        error=f"DuckDuckGo returned HTTP {resp.status}",
                    )
                html = await resp.text()

        results = _parse_ddg_html(html, query=query, max_results=n)
        logger.info("[Scraper] Extracted %d results for '%s'", len(results), query)
        return SearchResponse(query=query, results=results)

    except asyncio.TimeoutError:
        msg = f"Scraper timed out after {t}s for query='{query}'"
        logger.warning("[Scraper] %s", msg)
        return SearchResponse(query=query, error=msg)

    except Exception as exc:  # noqa: BLE001
        msg = f"Scraper failed: {exc}"
        logger.error("[Scraper] %s", msg)
        return SearchResponse(query=query, error=msg)


def _parse_ddg_html(html: str, query: str, max_results: int) -> list[SearchResult]:
    """Parse DuckDuckGo HTML result page into SearchResult objects."""
    soup = BeautifulSoup(html, "html.parser")
    results: list[SearchResult] = []

    for card in soup.select(".result")[:max_results]:
        title_tag = card.select_one(".result__title a")
        snippet_tag = card.select_one(".result__snippet")

        if not title_tag:
            continue

        title   = title_tag.get_text(strip=True)
        href    = title_tag.get("href", "")
        url     = _clean_ddg_url(href)
        snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

        if url:
            results.append(SearchResult(
                title=title,
                url=url,
                snippet=snippet,
                score=0.5,  # generic score for scraped results
                source="ddg_scraper",
            ))

    return results


def _clean_ddg_url(href: str) -> str:
    """Extract the real URL from the DuckDuckGo redirect wrapper."""
    match = re.search(r"uddg=([^&]+)", href)
    if match:
        from urllib.parse import unquote
        return unquote(match.group(1))
    # If no redirect, check if it's already a real URL
    if href.startswith("http"):
        return href
    return ""
