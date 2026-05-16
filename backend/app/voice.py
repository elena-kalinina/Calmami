"""Voice IO: TTS + STT.

Routing (VOICE_BACKEND env var):
- "gradium" → Gradium REST TTS (Olivia/EN, Elise/FR) + SLNG STT (medical-tuned)
- "slng"    → SLNG Unified API TTS + STT, OpenAI fallback on error
- "openai"  → OpenAI Whisper STT + OpenAI TTS (always-works fallback)

STT always routes through SLNG when a key is present (medical-tuned Nova 3).
OpenAI Whisper is the final fallback.

This module is the only place that knows about the routing logic; the rest
of the app (main.py, pipeline.py) just calls transcribe() and synthesize_speech().
"""
from __future__ import annotations

import logging
from io import BytesIO

from openai import AsyncOpenAI

from .config import get_settings
from .schemas import Language

logger = logging.getLogger(__name__)


def _openai() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=get_settings().openai_api_key)


# ── Public API ────────────────────────────────────────────────────────────────

async def transcribe(audio_bytes: bytes, language: Language = "en", filename: str = "input.webm") -> str:
    """STT: audio bytes → transcript string."""
    settings = get_settings()
    if settings.voice_backend == "slng" and settings.slng_api_key:
        try:
            from .slng import transcribe_slng
            return await transcribe_slng(audio_bytes, language, filename)
        except Exception as exc:
            logger.warning("SLNG STT failed (%s), falling back to OpenAI Whisper", exc)
    return await _transcribe_openai(audio_bytes, filename)


async def synthesize_speech(text: str, language: Language = "en") -> bytes:
    """TTS: text → audio bytes (WAV or MP3 depending on backend)."""
    settings = get_settings()

    if settings.voice_backend == "gradium" and settings.gradium_api_key:
        try:
            from .gradium import synthesize_speech_gradium
            return await synthesize_speech_gradium(text, language)
        except Exception as exc:
            logger.warning("Gradium TTS failed (%s), falling back to SLNG/OpenAI", exc)

    if settings.voice_backend in ("gradium", "slng") and settings.slng_api_key:
        try:
            from .slng import synthesize_speech_slng
            return await synthesize_speech_slng(text, language)
        except Exception as exc:
            logger.warning("SLNG TTS failed (%s), falling back to OpenAI TTS", exc)

    return await _synthesize_openai(text)


# ── OpenAI fallbacks ──────────────────────────────────────────────────────────

async def _transcribe_openai(audio_bytes: bytes, filename: str = "input.webm") -> str:
    settings = get_settings()
    client = _openai()
    result = await client.audio.transcriptions.create(
        model=settings.openai_stt_model,
        file=(filename, BytesIO(audio_bytes)),
    )
    return result.text or ""


async def _synthesize_openai(text: str) -> bytes:
    settings = get_settings()
    client = _openai()
    response = await client.audio.speech.create(
        model=settings.openai_tts_model,
        voice=settings.openai_tts_voice,
        input=text,
        response_format="mp3",
    )
    return response.content
