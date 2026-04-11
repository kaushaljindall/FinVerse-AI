"""
tools/browser/playwright.py

Playwright headless browser fallback. Runs locally to execute searches and DOM extraction.
"""

from __future__ import annotations

import urllib.parse

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from core.logger import get_logger

logger = get_logger(__name__)

async def run_playwright_flow(query: str, emitter) -> str:
    """
    Spins up a headless Chromium instance, performs a search, and returns extracted text.
    """
    await emitter.action(f"🌐 Playwright: Launching headless browser...", step="search")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            # Step 1: Navigate Context
            url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
            await emitter.action(f"⌨️ Playwright: Navigating & typed '{query}'...", step="search")
            await page.goto(url, timeout=7000)
            
            # Step 2: Extracting standard content
            await emitter.action("🔎 Playwright: Clicked / Extracting search DOM...", step="search")
            content = await page.content()
            await browser.close()
            
            # Parse DOM
            await emitter.action("📄 Playwright: Parsing product data...", step="search")
            soup = BeautifulSoup(content, "html.parser")
            results = soup.find_all("a", class_="result__url")
            snippets = soup.find_all("a", class_="result__snippet")
            
            raw_text = []
            for i in range(min(4, len(results))):
                url_text = results[i].get_text(strip=True) if i < len(results) else ""
                snip_text = snippets[i].get_text(strip=True) if i < len(snippets) else ""
                raw_text.append(f"Source: {url_text}\nContent: {snip_text}")
                
            final_content = "\n\n".join(raw_text)
            if not final_content:
                raise ValueError("Extractor returned empty DOM array.")
            return final_content
            
    except Exception as exc:
        logger.exception("[Playwright] Fallback browser execution failed: %s", exc)
        raise RuntimeError(f"Playwright fallback failed: {exc}")
