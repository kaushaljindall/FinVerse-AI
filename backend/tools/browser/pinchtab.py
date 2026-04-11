"""
tools/browser/pinchtab.py

PinchTab API client for real-time remote browser automation.
Connects to the local PinchTab server to execute physical browser commands.
"""

from __future__ import annotations

import httpx

from core.logger import get_logger

logger = get_logger(__name__)

PINCHTAB_URL = "http://localhost:9999/api/v1"

async def run_pinchtab_flow(query: str, emitter) -> str:
    """
    Connects to the PinchTab local server, streams actions, and extracts data.
    """
    await emitter.action(f"🌐 PinchTab: Opening target pages for '{query}'...", step="search")
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. Start browsing session
            await emitter.action(f"⌨️ PinchTab: Typing query '{query}'...", step="search")
            resp = await client.post(f"{PINCHTAB_URL}/browse", json={"query": query})
            resp.raise_for_status()
            session_id = resp.json().get("session_id")
            
            # 2. Extract DOM content
            await emitter.action("📄 PinchTab: Extracting deep product DOM...", step="search")
            ext_resp = await client.get(f"{PINCHTAB_URL}/extract/{session_id}")
            ext_resp.raise_for_status()
            
            return ext_resp.json().get("content", "")
            
    except Exception as exc:
        logger.warning("[PinchTab] Connection or execution isolated check failed: %s", exc)
        raise RuntimeError(f"PinchTab execution failed: {exc}")
