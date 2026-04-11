"""
core/logger.py

Structured, JSON-capable logger for FinVerse AI.
All modules import `get_logger(__name__)` — never configure logging elsewhere.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from core.constants import LOG_FORMAT, LOG_DATE_FORMAT


def _ensure_log_dir(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)


def get_logger(name: str, log_dir: Optional[Path] = None) -> logging.Logger:
    """
    Return a named logger with a console handler (always) and
    an optional rotating file handler.

    Args:
        name:    Module name (__name__).
        log_dir: If provided, also write logs to {log_dir}/{name}.log.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Already configured — avoid duplicate handlers
        return logger

    logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # ── Console handler ────────────────────────────────────────────────────
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    console.setLevel(logging.DEBUG)
    logger.addHandler(console)

    # ── File handler (optional) ────────────────────────────────────────────
    if log_dir is not None:
        _ensure_log_dir(log_dir)
        safe_name = name.replace(".", "_")
        fh = logging.FileHandler(log_dir / f"{safe_name}.log", encoding="utf-8")
        fh.setFormatter(formatter)
        fh.setLevel(logging.DEBUG)
        logger.addHandler(fh)

    logger.propagate = False
    return logger
