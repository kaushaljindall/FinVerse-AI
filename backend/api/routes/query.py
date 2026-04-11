"""
api/routes/query.py

REST endpoint for submitting queries (non-streaming alternative).

Useful for programmatic clients that don't support WebSockets.
Returns the final agent answer synchronously.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from core.logger import get_logger
from utils.helpers import sanitise_query

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["query"])


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="User query string")
    session_id: str | None = Field(None, description="Optional session identifier")


class QueryResponse(BaseModel):
    session_id: str | None
    query: str
    message: str


@router.post("/query", response_model=QueryResponse, summary="Submit a query (non-streaming)")
async def submit_query(body: QueryRequest) -> QueryResponse:
    """
    Phase 0: Returns a placeholder response.

    Phase 1: Wire this to agent_service.handle_query() using an
    in-memory event collector instead of a WebSocket emitter.
    """
    query = sanitise_query(body.query)
    logger.info("[QueryRoute] Received query='%s'", query[:80])

    return QueryResponse(
        session_id=body.session_id,
        query=query,
        message=(
            "REST query endpoint is active. "
            "For real-time streaming, connect via WebSocket at ws://host/ws/stream."
        ),
    )
