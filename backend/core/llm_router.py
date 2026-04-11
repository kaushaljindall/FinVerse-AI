"""
core/llm_router.py

Production LLM router with Groq as primary and Gemini as fallback.

Design principles:
  - Single entry point: `llm_router.complete(messages, ...)`
  - Caller never knows which provider was used — transparent fallback
  - All calls are async and timeout-guarded
  - Structured JSON output supported on both providers
  - Every fallback event is logged with full context
"""

from __future__ import annotations

import asyncio
import json
import logging
from enum import Enum
from typing import Any

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)


# ── Provider enum ──────────────────────────────────────────────────────────

class LLMProvider(str, Enum):
    GROQ   = "groq"
    GEMINI = "gemini"


# ── Result wrapper ─────────────────────────────────────────────────────────

class LLMResult:
    """Wraps an LLM response regardless of provider."""

    def __init__(
        self,
        content: str,
        provider: LLMProvider,
        model: str,
        raw: Any = None,
    ) -> None:
        self.content  = content
        self.provider = provider
        self.model    = model
        self.raw      = raw

    def as_json(self) -> dict:
        """Parse content as JSON. Raises ValueError if not valid JSON."""
        try:
            return json.loads(self.content)
        except json.JSONDecodeError as exc:
            # Try to extract JSON block if LLM wrapped it in markdown
            import re
            match = re.search(r"```(?:json)?\s*([\s\S]+?)```", self.content)
            if match:
                return json.loads(match.group(1).strip())
            raise ValueError(f"LLM did not return valid JSON: {exc}") from exc


# ── Groq driver ────────────────────────────────────────────────────────────

async def _call_groq(
    messages: list[dict],
    json_mode: bool = False,
    temperature: float | None = None,
    timeout: float | None = None,
) -> LLMResult:
    """
    Call the Groq API asynchronously.
    Raises RuntimeError if GROQ_API_KEY is missing or call fails.
    """
    if not settings.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    # Lazy import — avoids startup cost when Groq is not needed
    from groq import AsyncGroq  # type: ignore[import-untyped]

    client = AsyncGroq(api_key=settings.GROQ_API_KEY)

    kwargs: dict[str, Any] = {
        "model": settings.GROQ_MODEL,
        "messages": messages,
        "temperature": temperature if temperature is not None else settings.LLM_TEMPERATURE,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    t = timeout if timeout is not None else settings.LLM_TIMEOUT
    response = await asyncio.wait_for(
        client.chat.completions.create(**kwargs),
        timeout=t,
    )

    content = response.choices[0].message.content or ""
    return LLMResult(
        content=content,
        provider=LLMProvider.GROQ,
        model=settings.GROQ_MODEL,
        raw=response,
    )


# ── Gemini driver ──────────────────────────────────────────────────────────

async def _call_gemini(
    messages: list[dict],
    json_mode: bool = False,
    temperature: float | None = None,
    timeout: float | None = None,
) -> LLMResult:
    """
    Call the Gemini API asynchronously.
    Raises RuntimeError if GEMINI_API_KEY is missing or call fails.
    """
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    import google.generativeai as genai  # type: ignore[import-untyped]

    genai.configure(api_key=settings.GEMINI_API_KEY)

    # Convert OpenAI-style messages to a single prompt string
    prompt_parts: list[str] = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "system":
            prompt_parts.append(f"[System Instructions]\n{content}")
        else:
            prompt_parts.append(content)
    prompt = "\n\n".join(prompt_parts)

    gen_config_kwargs: dict[str, Any] = {
        "temperature": temperature if temperature is not None else settings.LLM_TEMPERATURE,
    }
    if json_mode:
        gen_config_kwargs["response_mime_type"] = "application/json"

    model = genai.GenerativeModel(
        model_name=settings.GEMINI_MODEL,
        generation_config=genai.GenerationConfig(**gen_config_kwargs),
    )

    t = timeout if timeout is not None else settings.LLM_TIMEOUT
    response = await asyncio.wait_for(
        model.generate_content_async(prompt),
        timeout=t,
    )

    content = response.text or ""
    return LLMResult(
        content=content,
        provider=LLMProvider.GEMINI,
        model=settings.GEMINI_MODEL,
        raw=response,
    )


# ── Public router ──────────────────────────────────────────────────────────

class LLMRouter:
    """
    Transparent LLM router: Groq → Gemini fallback.

    Usage:
        result = await llm_router.complete(messages, json_mode=True)
        data   = result.as_json()
    """

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float | None = None,
        timeout: float | None = None,
    ) -> LLMResult:
        """
        Execute an LLM completion with automatic provider fallback.

        Args:
            messages:    Chat messages in OpenAI format.
            json_mode:   Request structured JSON output.
            temperature: Override default temperature.
            timeout:     Override default timeout (seconds).

        Returns:
            LLMResult from whichever provider succeeded first.

        Raises:
            RuntimeError: If all providers fail.
        """
        errors: list[str] = []

        # ── Primary: Groq ──────────────────────────────────────────────────
        if settings.GROQ_API_KEY:
            try:
                result = await _call_groq(messages, json_mode=json_mode,
                                          temperature=temperature, timeout=timeout)
                logger.debug("[LLMRouter] Groq succeeded (model=%s)", result.model)
                return result
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Groq: {exc}")
                logger.warning("[LLMRouter] Groq failed — activating Gemini fallback. Reason: %s", exc)
        else:
            logger.debug("[LLMRouter] Groq skipped — GROQ_API_KEY not set.")

        # ── Fallback: Gemini ───────────────────────────────────────────────
        if settings.GEMINI_API_KEY:
            try:
                result = await _call_gemini(messages, json_mode=json_mode,
                                            temperature=temperature, timeout=timeout)
                logger.info("[LLMRouter] ⚡ Gemini fallback used (model=%s)", result.model)
                return result
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Gemini: {exc}")
                logger.error("[LLMRouter] Gemini also failed: %s", exc)
        else:
            logger.debug("[LLMRouter] Gemini skipped — GEMINI_API_KEY not set.")

        raise RuntimeError(
            f"All LLM providers failed. Errors: {' | '.join(errors)}"
        )


# ── Singleton ──────────────────────────────────────────────────────────────
llm_router = LLMRouter()
