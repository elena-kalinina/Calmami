"""Gradium TTS REST client.

Endpoint:  POST https://api.gradium.ai/api/post/speech/tts
Auth:      x-api-key header
Docs:      https://docs.gradium.ai/guides/text-to-speech-rest

Only TTS — STT is handled by SLNG or OpenAI Whisper.
"""
from __future__ import annotations

import httpx

from .config import get_settings
from .schemas import Language

_URL = "https://api.gradium.ai/api/post/speech/tts"
_TIMEOUT = 30.0


async def synthesize_speech_gradium(text: str, language: Language) -> bytes:
    """Call Gradium REST TTS. Returns raw WAV bytes.

    Voice is selected from config based on language:
      EN → gradium_voice_id_en (Olivia by default)
      FR → gradium_voice_id_fr (Elise by default)

    Raises httpx.HTTPStatusError on 4xx/5xx, RuntimeError if body is empty.
    """
    settings = get_settings()
    voice_id = settings.gradium_voice_id_fr if language == "fr" else settings.gradium_voice_id_en

    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        r = await client.post(
            _URL,
            headers={
                "x-api-key": settings.gradium_api_key,
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "voice_id": voice_id,
                "output_format": "wav",
                "only_audio": True,
            },
        )
        r.raise_for_status()

    if len(r.content) < 100:
        raise RuntimeError(f"Gradium TTS returned suspiciously small body ({len(r.content)} bytes)")
    return r.content
