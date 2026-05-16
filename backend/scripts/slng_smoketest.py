"""Voice smoketest — SLNG TTS/STT + Gradium TTS.

Calls every configured voice model so you can listen and pick the best one
BEFORE wiring it into the live pipeline. Outputs land in slng_out/.

Usage:
    cd backend
    python -m scripts.slng_smoketest                   # SLNG TTS + STT + Gradium TTS
    python -m scripts.slng_smoketest --only tts        # SLNG TTS only
    python -m scripts.slng_smoketest --only stt        # SLNG STT only
    python -m scripts.slng_smoketest --only gradium    # Gradium TTS only
    python -m scripts.slng_smoketest --lang fr         # French sample text
    python -m scripts.slng_smoketest --tts-model slng/rime/arcana:3-en --voice luna

Notes on SLNG URL structure (verified against docs.slng.ai AsyncAPI specs):
- SLNG-hosted TTS:  https://api.slng.ai/v1/bridges/unmute/tts/slng/<provider>/<model>
                    e.g. rime/arcana:3-en, deepgram/aura:2-en
- Native/proxied:   https://api.slng.ai/v1/tts/<provider>/<model>
                    e.g. kugelaudio/kugel:2, murf/murftts:falcon, soniox/tts-rt:v1
- STT (all):        https://api.slng.ai/v1/bridges/unmute/stt/<model_path>
- Cartesia Sonic 3: WebSocket-only (init protocol) — not testable via plain HTTP POST.
- Deepgram Aura 2:  Do NOT send a 'config' wrapper — the bridge forwards raw to Deepgram.
- Kugel 2:          Requires integer 'voice_id', not a string voice name.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402


GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
GREY = "\033[90m"
RESET = "\033[0m"

OUT_DIR = Path(__file__).resolve().parent / "slng_out"

# TTS candidates: (label, full_url, request_body_dict)
# Paths and body shapes verified from docs.slng.ai AsyncAPI specs.
#
# Two distinct base URLs exist in SLNG:
#   /v1/bridges/unmute/tts/<path>  — SLNG-hosted models (Rime, Deepgram SLNG-hosted)
#   /v1/tts/<path>                 — Provider-proxied / native models (Kugel, Murf, Soniox)
#
# Cartesia Sonic 3 uses WebSocket-only (init message protocol) — not testable via HTTP POST.
_BRIDGE = "https://api.slng.ai/v1/bridges/unmute/tts"
_NATIVE = "https://api.slng.ai/v1/tts"

TTS_CANDIDATES: list[tuple[str, str, dict]] = [
    (
        "rime_arcana_v3",
        f"{_BRIDGE}/slng/rime/arcana:3-en",
        {"model": "slng/rime/arcana:3-en", "voice": "luna", "text": "SAMPLE"},
    ),
    (
        "deepgram_aura_2",
        f"{_BRIDGE}/slng/deepgram/aura:2-en",
        # No 'config' wrapper — Deepgram bridge rejects it with PAYLOAD_ERROR.
        # Use a warm female voice; swap to aura-2-hera-en or aura-2-athena-en if preferred.
        {"model": "slng/deepgram/aura:2-en", "voice": "aura-2-asteria-en", "text": "SAMPLE"},
    ),
    (
        "soniox_tts_v1",
        f"{_NATIVE}/soniox/tts-rt:v1",
        # "Adrian" = warm male EN voice. Other voices: "Emma", "Charlotte", "James".
        {"model": "tts-rt-v1", "voice": "Adrian", "text": "SAMPLE"},
    ),
    # ── WebSocket-only (HTTP POST returns 404 — skip these for HTTP smoketest) ─────
    # Cartesia Sonic 3:   wss://api.slng.ai/v1/tts/cartesia/sonic:3    {"type":"init",...}
    # Murf Falcon:        wss://api.slng.ai/v1/tts/murf/murftts:falcon  {"type":"init",...}
    # Kugel 2:            wss://api.slng.ai/v1/tts/kugelaudio/kugel:2   {"model_id":"kugel-1-turbo","voice_id":268}
]

# STT candidates: (label, model_path, language).
STT_CANDIDATES: list[tuple[str, str, str]] = [
    ("nova_3_medical_en",  "deepgram/nova-3-medical",         "en"),
    ("nova_3_multi_en",    "deepgram/nova:3",                 "en"),
    ("nova_3_multi_fr",    "deepgram/nova:3",                 "fr"),
    ("soniox_rt_v4_en",    "soniox/speech-ai-real-time:v4",  "en"),
    ("soniox_rt_v4_fr",    "soniox/speech-ai-real-time:v4",  "fr"),
]

# Gradium TTS candidates: (label, voice_id, language)
# REST endpoint: POST https://api.gradium.ai/api/post/speech/tts
# Auth: x-api-key header  (set GRADIUM_API_KEY in .env)
# Voice library: https://docs.gradium.ai/guides/voices/all-voices
GRADIUM_CANDIDATES: list[tuple[str, str, str]] = [
    ("gradium_olivia_en",  "kr-Om35JRqmA3Hzq", "en"),   # Olivia  — warm, young adult, US
    ("gradium_kaitlyn_en", "56DcpvEI0Gawpidh", "en"),   # Kaitlyn — challenger EN voice
    ("gradium_claire_fr",  "zIGaffB0kKEBG_8u", "fr"),   # Claire  — confirmed FR voice
]

SAMPLE_EN = (
    "Hi Sarah. I know you're nervous about tomorrow. Take a slow breath with me. "
    "Your surgical team has done this thousands of times, and they will take good "
    "care of you. We can go through anything you're worried about, at your pace."
)

SAMPLE_FR = (
    "Bonjour Marie. Je sais que demain vous rend nerveuse. Respirez doucement avec moi. "
    "Votre équipe chirurgicale a fait cette intervention des milliers de fois et "
    "prendra bien soin de vous. Nous pouvons revoir tout ce qui vous inquiète, à votre rythme."
)


def ok(label: str, detail: str = "") -> None:
    print(f"{GREEN}OK  {RESET}{label} {GREY}{detail}{RESET}")


def fail(label: str, detail: str) -> None:
    print(f"{RED}FAIL{RESET} {label} {GREY}{detail}{RESET}")


def warn(label: str, detail: str = "") -> None:
    print(f"{YELLOW}WARN{RESET} {label} {GREY}{detail}{RESET}")


def _stt_url(model_path: str) -> str:
    return f"https://api.slng.ai/v1/bridges/unmute/stt/{model_path}"


def _headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"}


async def run_tts(label: str, url: str, body: dict, text: str, api_key: str) -> bool:
    OUT_DIR.mkdir(exist_ok=True)
    # Substitute the real sample text in place of the placeholder.
    merged = {**body, "text": text}
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            r = await client.post(
                url,
                headers={**_headers(api_key), "Content-Type": "application/json"},
                json=merged,
            )
        except Exception as e:  # noqa: BLE001
            fail(f"tts {label}", f"network error: {e}")
            return False

    if r.status_code >= 400:
        fail(f"tts {label}", f"HTTP {r.status_code} — {r.text[:200]}")
        return False

    audio = r.content
    if len(audio) < 2000:
        fail(f"tts {label}", f"suspiciously small ({len(audio)} bytes)")
        return False

    ct = r.headers.get("content-type", "")
    ext = "mp3" if "mpeg" in ct or "mp3" in ct else "ogg" if "ogg" in ct else "wav"
    out = OUT_DIR / f"{label}.{ext}"
    out.write_bytes(audio)
    ok(f"tts {label}", f"{len(audio)} bytes → {out.name}  [open to listen]")
    return True


async def run_gradium_tts(label: str, voice_id: str, lang: str, text_en: str, text_fr: str, api_key: str) -> bool:
    OUT_DIR.mkdir(exist_ok=True)
    text = text_fr if lang == "fr" else text_en
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            r = await client.post(
                "https://api.gradium.ai/api/post/speech/tts",
                headers={"x-api-key": api_key, "Content-Type": "application/json"},
                json={"text": text, "voice_id": voice_id, "output_format": "wav", "only_audio": True},
            )
        except Exception as e:  # noqa: BLE001
            fail(f"gradium {label}", f"network error: {e}")
            return False

    if r.status_code >= 400:
        fail(f"gradium {label}", f"HTTP {r.status_code} — {r.text[:200]}")
        return False

    audio = r.content
    if len(audio) < 2000:
        fail(f"gradium {label}", f"suspiciously small ({len(audio)} bytes)")
        return False

    out = OUT_DIR / f"{label}.wav"
    out.write_bytes(audio)
    ok(f"gradium {label}", f"{len(audio)} bytes → {out.name}  [open to listen]")
    return True


async def run_stt(label: str, model_path: str, language: str, audio_path: Path, api_key: str) -> bool:
    if not audio_path.exists():
        warn(f"stt {label}", f"no probe audio at {audio_path} — run TTS first")
        return True
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            with audio_path.open("rb") as fh:
                r = await client.post(
                    _stt_url(model_path),
                    headers=_headers(api_key),
                    files={"audio": (audio_path.name, fh, "audio/wav")},
                    data={"language": language},
                )
        except Exception as e:  # noqa: BLE001
            fail(f"stt {label}", f"network error: {e}")
            return False

    if r.status_code >= 400:
        fail(f"stt {label}", f"HTTP {r.status_code} — {r.text[:200]}")
        return False

    try:
        payload = r.json()
    except Exception:
        fail(f"stt {label}", f"non-JSON response: {r.text[:200]!r}")
        return False

    transcript = _extract_transcript(payload)
    if not transcript:
        warn(f"stt {label}", f"transcript not found, keys={list(payload.keys())}")
        return False
    ok(f"stt {label}", f"transcript={transcript!r}")
    return True


def _extract_transcript(payload: object) -> str:
    """Walk common provider response shapes to find transcript text."""
    if isinstance(payload, dict):
        for k in ("text", "transcript", "transcription"):
            v = payload.get(k)
            if isinstance(v, str) and v.strip():
                return v
        # Deepgram style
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


async def main() -> int:
    parser = argparse.ArgumentParser(description="Voice smoketest for Calmami (SLNG + Gradium)")
    parser.add_argument("--only", choices=["tts", "stt", "gradium", "all"], default="all")
    parser.add_argument("--lang", choices=["en", "fr"], default="en")
    parser.add_argument("--tts-model", help="Test a single TTS model path")
    parser.add_argument("--voice", default="default")
    parser.add_argument("--probe-audio", help="WAV/MP3 file to feed into STT tests")
    args = parser.parse_args()

    settings = get_settings()
    api_key = settings.slng_api_key or os.environ.get("SLNG_API_KEY", "")
    gradium_key = settings.gradium_api_key or os.environ.get("GRADIUM_API_KEY", "")

    # Debug: show which .env was loaded so you can spot path mismatches fast.
    from app.config import _ENV_FILE
    print(f"{GREY}env file     : {_ENV_FILE}{RESET}")
    print(f"{GREY}slng_key     : {'set (' + str(len(api_key)) + ' chars)' if api_key else 'MISSING'}{RESET}")
    print(f"{GREY}gradium_key  : {'set (' + str(len(gradium_key)) + ' chars)' if gradium_key else 'MISSING'}{RESET}\n")

    if not api_key and args.only in ("tts", "stt", "all"):
        print(f"{YELLOW}SLNG_API_KEY not set — SLNG tests will be skipped.{RESET}")
    if not gradium_key and args.only in ("gradium", "all"):
        print(f"{YELLOW}GRADIUM_API_KEY not set — Gradium tests will be skipped.{RESET}")
    if not api_key and not gradium_key:
        print(f"{RED}No API keys found. Set SLNG_API_KEY and/or GRADIUM_API_KEY in {_ENV_FILE}{RESET}")
        return 2
    print(f"Outputs: {OUT_DIR}\n")

    failures = 0

    if args.only in ("gradium", "all") and gradium_key:
        print(f"{GREY}── Gradium TTS ──────────────────────────────────{RESET}")
        for label, voice_id, lang in GRADIUM_CANDIDATES:
            if not await run_gradium_tts(label, voice_id, lang, SAMPLE_EN, SAMPLE_FR, gradium_key):
                failures += 1

    if args.only in ("tts", "all") and api_key:
        print(f"{GREY}── SLNG TTS ─────────────────────────────────────{RESET}")
        if args.tts_model:
            # CLI override: build a minimal body with the provided model and voice.
            candidates = [(
                "custom",
                f"https://api.slng.ai/v1/bridges/unmute/tts/{args.tts_model}",
                {"model": args.tts_model, "voice": args.voice},
            )]
        else:
            candidates = TTS_CANDIDATES
        slng_text = SAMPLE_FR if args.lang == "fr" else SAMPLE_EN
        for label, url, body in candidates:
            if not await run_tts(label, url, body, slng_text, api_key):
                failures += 1

    if args.only in ("stt", "all"):
        print(f"\n{GREY}── STT ─────────────────────────────────────────{RESET}")
        probe = Path(args.probe_audio) if args.probe_audio else _best_probe_audio()
        if not probe:
            warn("stt", "no probe audio — run TTS first or pass --probe-audio path/to/file.wav")
        else:
            print(f"Probe audio: {probe}\n")
            for label, model_path, lang in STT_CANDIDATES:
                if not await run_stt(label, model_path, lang, probe, api_key):
                    failures += 1

    print()
    if failures == 0:
        print(f"{GREEN}All voice tests passed.{RESET}")
        if OUT_DIR.exists():
            wavs = list(OUT_DIR.glob("*"))
            if wavs:
                print(f"{GREY}Open these files and pick your preferred voice:{RESET}")
                for w in sorted(wavs):
                    print(f"  {w}")
        return 0
    print(f"{YELLOW}{failures} test(s) failed. Adjust model paths or voices above and re-run.{RESET}")
    return 1


def _best_probe_audio() -> Path | None:
    if not OUT_DIR.exists():
        return None
    for ext in ("wav", "mp3", "ogg"):
        for p in sorted(OUT_DIR.glob(f"*.{ext}")):
            return p
    return None


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
