"""Environment configuration loaded once at startup."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env relative to this file so it's found regardless of CWD.
# Searches: backend/app/../.env (backend/.env) then backend/app/../../.env (root .env)
_HERE = Path(__file__).resolve().parent
_ENV_CANDIDATES = [
    _HERE.parent / ".env",   # backend/.env
    _HERE.parent.parent / ".env",  # Calmami/.env  ← where your keys live
]
_ENV_FILE = next((str(p) for p in _ENV_CANDIDATES if p.exists()), ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    # ── Core API keys ──────────────────────────────────────────────────────────
    openai_api_key: str = ""
    tavily_api_key: str = ""
    fal_key: str = ""
    slng_api_key: str = ""
    gradium_api_key: str = ""

    # ── URLs ───────────────────────────────────────────────────────────────────
    public_base_url: str = "http://localhost:5173"
    slng_base_url: str = "https://api.slng.ai/v1"

    # ── Storage ────────────────────────────────────────────────────────────────
    store_backend: Literal["json", "sqlite"] = "json"
    sqlite_path: str = "./data/sessions.db"

    # ── OpenAI models ─────────────────────────────────────────────────────────
    openai_synthesis_model: str = "gpt-4o"
    openai_chat_model: str = "gpt-4o-mini"
    openai_stt_model: str = "whisper-1"
    openai_tts_model: str = "gpt-4o-mini-tts"
    openai_tts_voice: str = "sage"

    # ── Voice backend ─────────────────────────────────────────────────────────
    # "gradium" → Gradium REST TTS + SLNG STT  ← recommended (best voices)
    # "slng"    → SLNG Unified API TTS + STT, OpenAI as fallback
    # "openai"  → everything through OpenAI directly (always-works fallback)
    voice_backend: Literal["gradium", "slng", "openai"] = "gradium"

    # Gradium TTS — REST endpoint, x-api-key auth, voice_id is an opaque string.
    # Voice library: https://docs.gradium.ai/guides/voices/all-voices
    # Confirmed IDs (2026-05-16):
    #   Olivia  kr-Om35JRqmA3Hzq  EN/US  Young Adult  Feminine  warm
    #   Elise   b35yykvVppLXyw_l  FR/FR  Adult        Feminine  warm & smooth (flagship)
    gradium_voice_id_en: str = "kr-Om35JRqmA3Hzq"   # Olivia
    gradium_voice_id_fr: str = "zIGaffB0kKEBG_8u"   # Claire

    # SLNG TTS — confirmed HTTP-capable models (smoketest 2026-05-16):
    #   slng/rime/arcana:3-en   via /v1/bridges/unmute/tts/ — warm, emotional (luna voice)
    #   slng/deepgram/aura:2-en via /v1/bridges/unmute/tts/ — crisp female  (aura-2-asteria-en)
    #   tts-rt-v1               via /v1/tts/soniox/tts-rt:v1 — multilingual (Adrian / Emma)
    # Cartesia sonic:3, Murf murftts:falcon, Kugel kugel:2 = WebSocket-only.
    slng_tts_model: str = "slng/rime/arcana:3-en"
    slng_tts_voice: str = "luna"
    slng_tts_model_fr: str = "slng/rime/arcana:3-en"
    slng_tts_voice_fr: str = "luna"

    # SLNG STT — Nova 3 Medical understands patient medical vocabulary (EN only).
    # Multilingual Nova 3 (proxy) handles FR.
    slng_stt_model_en: str = "deepgram/nova-3-medical"
    slng_stt_model_fr: str = "deepgram/nova:3"

    # ── fal.ai ────────────────────────────────────────────────────────────────
    # Correct slug confirmed from fal.ai model catalog (text-to-3D endpoint).
    fal_tripo_model: str = "tripo3d/h3.1/text-to-3d"

    # ── CORS ──────────────────────────────────────────────────────────────────
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
