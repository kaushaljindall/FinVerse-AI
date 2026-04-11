"""
tools/fallback.py

Generic async browser fallback handler.
Implements the chain: PinchTab -> Playwright -> Tavily -> Cached JSON

Required for Phase 3 Browser Integration.
"""

from __future__ import annotations

import asyncio
from typing import Any, Callable, Coroutine

from core.logger import get_logger
from streaming.emitter import StreamEmitter
from tools.browser.pinchtab import run_pinchtab_flow
from tools.browser.playwright import run_playwright_flow

logger = get_logger(__name__)

AsyncCallable = Callable[[str, StreamEmitter], Coroutine[Any, Any, str]]

async def execute_browser_with_fallback(query: str, emitter: StreamEmitter) -> tuple[str, str]:
    """
    Executes search intent on real browser. If failure occurs, steps down gently.
    Returns: (extracted_text: str, method_used: str)
    """
    await emitter.thinking("🧠 Choosing optimal browser extraction engine...", step="search")
    
    # 1. Try PinchTab
    try:
        await emitter.action("🔄 Attempting primary engine: PinchTab", step="search")
        # Attempt with 1 retry
        for attempt in range(2):
            try:
                res = await asyncio.wait_for(run_pinchtab_flow(query, emitter), timeout=10.0)
                await emitter.action("✅ PinchTab extraction successful.", step="search")
                return res, "pinchtab"
            except Exception as e:
                if attempt == 0:
                    await emitter.action(f"⚠️ PinchTab attempt 1 failed ({e}). Retrying...", step="search")
        raise RuntimeError("PinchTab exhausted")
    except Exception as e:
        logger.warning(f"PinchTab failed entirely: {e}")
        await emitter.action("⚠️ PinchTab failed. Falling back to Playwright...", step="search")
    
    # 2. Try Playwright
    try:
        for attempt in range(2):
            try:
                res = await asyncio.wait_for(run_playwright_flow(query, emitter), timeout=12.0)
                await emitter.action("✅ Playwright extraction successful.", step="search")
                return res, "playwright"
            except Exception as e:
                if attempt == 0:
                    await emitter.action(f"⚠️ Playwright attempt 1 failed ({e}). Retrying...", step="search")
        raise RuntimeError("Playwright exhausted")
    except Exception as e:
        logger.warning(f"Playwright failed entirely: {e}")
        await emitter.error(f"Browser extraction failed. Switching to Tavily API...", step="search")
        
    return "", "tavily"
