"""
tools/search/tavily.py

Placeholder for Tavily search tool.
Replace the body of `tavily_search` with real Tavily SDK calls in Phase 1.
"""

from __future__ import annotations

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)


async def tavily_search(query: str, max_results: int = 5) -> dict:
    """
    Phase 0 placeholder — returns a simulated empty response.

    Phase 1 implementation:
        from tavily import AsyncTavilyClient
        client = AsyncTavilyClient(api_key=settings.TAVILY_API_KEY)
        return await client.search(query, max_results=max_results)
    """
    if not settings.TAVILY_API_KEY:
        logger.warning("[Tavily] TAVILY_API_KEY not configured — returning empty results.")
        return {"results": [], "query": query, "source": "tavily_placeholder"}

    # ── Phase 1: uncomment and install `tavily-python` ────────────────────
    # from tavily import AsyncTavilyClient  # noqa: ERA001
    # client = AsyncTavilyClient(api_key=settings.TAVILY_API_KEY)
    # return await client.search(query, max_results=max_results)

    logger.debug("[Tavily] Placeholder called with query='%s'", query)
    return {"results": [], "query": query, "source": "tavily_placeholder"}
