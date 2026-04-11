"""
tools/browser/pinchtab.py

Placeholder for PinchTab browser automation tool.
Replace the body of `pinchtab_search` with real PinchTab SDK calls in Phase 1.
"""

from __future__ import annotations

from core.logger import get_logger

logger = get_logger(__name__)


async def pinchtab_search(query: str) -> dict:
    """
    Phase 0 placeholder — always raises NotImplementedError so the
    fallback system automatically progresses to Playwright / Tavily.

    Phase 1 implementation:
        from pinchtab import PinchTab
        async with PinchTab() as tab:
            results = await tab.search(query)
            return results
    """
    logger.debug("[PinchTab] Placeholder called with query='%s'", query)
    raise NotImplementedError("PinchTab integration not yet implemented (Phase 1).")
