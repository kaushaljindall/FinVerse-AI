"""
api/routes/health.py

Health-check endpoint.

Returns application status, version, and uptime. Used by load balancers,
monitoring tools, and the frontend's connection check.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from core.config import settings

router = APIRouter(prefix="/api", tags=["health"])

_START_TIME = time.time()


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    uptime_seconds: float
    timestamp: str


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check() -> HealthResponse:
    """Return current application health and metadata."""
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        uptime_seconds=round(time.time() - _START_TIME, 2),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
