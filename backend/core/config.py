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
    AGENT_STEP_DELAY: float = 0.8   # seconds between agent steps (streaming feel)
    AGENT_MAX_RETRIES: int = 3

    # ── External APIs (placeholders — set in .env) ─────────────────────────
    TAVILY_API_KEY: str = ""
    OPENAI_API_KEY: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()


# Convenience alias
settings = get_settings()
