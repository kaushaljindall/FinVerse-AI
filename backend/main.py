"""
main.py

FinVerse AI — FastAPI application entry point.

Responsibilities:
  - Create and configure the FastAPI app
  - Register all routers (REST + WebSocket)
  - Configure CORS
  - Lifespan: ensure data directory and seed files exist
  - Expose a uvicorn entry point for `python main.py`
"""

from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.health import router as health_router
from api.routes.query import router as query_router
from api.routes.transactions import router as tx_router
from api.routes.finance import router as finance_router
from api.routes.wishlist import router as wishlist_router
from api.websocket.stream import router as ws_router
from api.routers.documents import router as doc_router
from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__, log_dir=settings.LOG_DIR)


# -- Lifespan ---------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    logger.info("-" * 60)
    logger.info("  %s v%s  - starting up", settings.APP_NAME, settings.APP_VERSION)
    logger.info("-" * 60)

    _ensure_data_files()

    yield  # ← app is running

    logger.info("-" * 60)
    logger.info("  %s - shutting down", settings.APP_NAME)
    logger.info("-" * 60)


def _ensure_data_files() -> None:
    """Create the data directory and seed JSON files if they don't exist."""
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)

    seed_files: dict[str, object] = {
        "users.json": [],
        "transactions.json": [],
        "logs.json": [],
    }

    for filename, default in seed_files.items():
        fpath: Path = settings.DATA_DIR / filename
        if not fpath.exists():
            fpath.write_text(json.dumps(default, indent=2), encoding="utf-8")
            logger.info("Created seed data file: %s", fpath)


# ── App factory ────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Real-time AI financial analysis engine with streaming agent pipeline.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── CORS ───────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from api.routes.auth import router as auth_router
    # ── Routers ────────────────────────────────────────────────────────────
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(query_router)
    app.include_router(doc_router)
    app.include_router(tx_router)           # Transactions + user memory API
    app.include_router(finance_router)      # City cost, baseline, profile insights
    app.include_router(wishlist_router)     # Future purchases / wishlist
    app.include_router(ws_router)           # WebSocket router

    return app


app = create_app()


# ── Dev entrypoint ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info",
    )
