"""
core/config.py

Application configuration loaded from environment variables.
All settings are centralized here — never hardcode values elsewhere.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ────────────────────────────────────────────────────────────────
    APP_NAME: str = "FinVerse AI"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # ── Server ─────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ── Paths ──────────────────────────────────────────────────────────────
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    LOG_DIR: Path = BASE_DIR / "logs"

    # ── WebSocket ──────────────────────────────────────────────────────────
    WS_MAX_CONNECTIONS: int = 100
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds

    # ── Agent ──────────────────────────────────────────────────────────────
    AGENT_MAX_RETRIES: int = 2

    # ── LLM ────────────────────────────────────────────────────────────────
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    LLM_TIMEOUT: float = 30.0       # seconds per LLM call
    LLM_TEMPERATURE: float = 0.1    # low temperature for structured outputs

    # ── Search ─────────────────────────────────────────────────────────────
    TAVILY_API_KEY: str = ""
    TAVILY_MAX_RESULTS: int = 5
    SEARCH_TIMEOUT: float = 10.0    # seconds per search query
    SEARCH_MAX_CONCURRENT: int = 3  # parallel search queries

    # ── Legacy (kept for compatibility) ────────────────────────────────────
    OPENAI_API_KEY: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()


# Convenience alias
settings = get_settings()
