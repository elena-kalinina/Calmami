"""SLNG Unified API client — TTS and STT.

Two URL patterns exist (verified 2026-05-16):
  /v1/bridges/unmute/tts/<model>  — SLNG-hosted models (rime/arcana, deepgram/aura)
  /v1/tts/<model>                 — Native/proxied models (soniox/tts-rt:v1)

Rule: if the model path starts with "slng/" → use the bridge URL; otherwise use /v1/tts/.
"""
from __future__ import annotations

from io import BytesIO

import httpx

from .config import get_settings
from .schemas import Language


_BRIDGE = "https://api.slng.ai/v1/bridges/unmute/tts"
_NATIVE = "https://api.slng.ai/v1/tts"
_STT_BASE = "https://api.slng.ai/v1/bridges/unmute/stt"
_TIMEOUT = 30.0


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {get_settings().slng_api_key}"}


def _tts_url(model: str) -> str:
    """Pick the right base URL for a given model path."""
    return f"{_BRIDGE}/{model}" if model.startswith("slng/") else f"{_NATIVE}/{model}"


async def synthesize_speech_slng(text: str, language: Language) -> bytes:
    """Call SLNG TTS. Returns raw audio bytes (WAV or MP3 depending on provider).

    Picks model/voice from config based on language.
    Raises httpx.HTTPStatusError on 4xx/5xx, RuntimeError if empty body.
    """
    settings = get_settings()
    if language == "fr":
        model = settings.slng_tts_model_fr
        voice = settings.slng_tts_voice_fr
    else:
        model = settings.slng_tts_model
        voice = settings.slng_tts_voice

    body: dict = {"model": model, "text": text}
    if voice:
        body["voice"] = voice

    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        r = await client.post(
            _tts_url(model),
            headers={**_headers(), "Content-Type": "application/json"},
            json=body,
        )
        r.raise_for_status()

    if len(r.content) < 100:
        raise RuntimeError(f"SLNG TTS returned suspiciously small body ({len(r.content)} bytes)")
    return r.content


async def transcribe_slng(audio_bytes: bytes, language: Language, filename: str = "input.webm") -> str:
    """Call SLNG STT. Routes to Nova 3 Medical for EN (handles medical vocabulary),
    multilingual Nova 3 proxy for FR.

    Returns the transcript string.
    """
    settings = get_settings()
    model = settings.slng_stt_model_en if language == "en" else settings.slng_stt_model_fr

    url = f"{_STT_BASE}/{model}"
    lang_code = "en-US" if language == "en" else "fr"

    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        r = await client.post(
            url,
            headers=_headers(),
            files={"audio": (filename, BytesIO(audio_bytes), "audio/webm")},
            data={"language": lang_code},
        )
        r.raise_for_status()

    return _extract_transcript(r.json())


def _extract_transcript(payload: object) -> str:
    """Walk common STT provider response shapes to find transcript text."""
    if isinstance(payload, dict):
        for k in ("text", "transcript", "transcription"):
            v = payload.get(k)
            if isinstance(v, str) and v.strip():
                return v
        # Deepgram: results.channels[0].alternatives[0].transcript
        try:
            return payload["results"]["channels"][0]["alternatives"][0]["transcript"]  # type: ignore[index]
        except Exception:
            pass
        for v in payload.values():
            found = _extract_transcript(v)
            if found:
                return found
    elif isinstance(payload, list):
        for item in payload:
            found = _extract_transcript(item)
            if found:
                return found
    return ""
