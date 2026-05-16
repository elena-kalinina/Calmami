"""Run BEFORE the hackathon. Confirms every provider works with our keys.

Usage:
    cd backend
    cp .env.example .env       # fill in keys
    python -m scripts.api_smoketests

Exit code 0 if all green. Each provider prints a single line: OK or FAIL with reason.
"""
from __future__ import annotations

import asyncio
import os
import sys
import traceback
from pathlib import Path

# Make `app` importable when running as a script from /backend.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.gradium import synthesize_speech_gradium  # noqa: E402
from app.llm import synthesize_bundle  # noqa: E402
from app.research import find_image, gather_research  # noqa: E402
from app.three_d import generate_glb  # noqa: E402
from app.voice import synthesize_speech, transcribe  # noqa: E402


GREEN = "\033[92m"
RED = "\033[91m"
GREY = "\033[90m"
RESET = "\033[0m"


def ok(label: str, detail: str = "") -> None:
    print(f"{GREEN}OK  {RESET}{label} {GREY}{detail}{RESET}")


def fail(label: str, detail: str) -> None:
    print(f"{RED}FAIL{RESET} {label} {GREY}{detail}{RESET}")


async def test_openai_structured() -> bool:
    """Cheapest meaningful test: do a one-stage synthesis on a tiny fake case."""
    try:
        bundle = await synthesize_bundle(
            patient_name="Alex",
            procedure_label="Arthroscopic meniscectomy",
            medical_note="Right knee medial meniscus tear, arthroscopic partial meniscectomy planned.",
            research_summary=(
                "Meniscectomy removes torn meniscus tissue arthroscopically. "
                "Recovery typically 4-6 weeks. Low complication rate."
            ),
            language="en",
        )
        if len(bundle.stages) != 3:
            raise ValueError(f"expected 3 stages, got {len(bundle.stages)}")
        ok("openai structured synthesis", f"stages={len(bundle.stages)} summary={bundle.patient_friendly_summary[:60]!r}")
        return True
    except Exception as e:  # noqa: BLE001
        fail("openai structured synthesis", f"{type(e).__name__}: {e}")
        return False


async def test_tavily_search() -> bool:
    try:
        bundle = await gather_research("aortic valve replacement", "en")
        if not bundle.summary:
            raise ValueError("empty summary")
        ok("tavily search", f"summary_chars={len(bundle.summary)} sources={len(bundle.sources)}")
        return True
    except Exception as e:  # noqa: BLE001
        fail("tavily search", f"{type(e).__name__}: {e}")
        return False


async def test_tavily_image() -> bool:
    try:
        url = await find_image("anatomy diagram of human heart")
        ok("tavily image", url or "no image returned")
        return bool(url)
    except Exception as e:  # noqa: BLE001
        fail("tavily image", f"{type(e).__name__}: {e}")
        return False


async def test_fal_tripo() -> bool:
    """Generates one real GLB. ~30-60s. Confirms the keystone visual works end-to-end."""
    try:
        url = await generate_glb(
            "a simple stylised low-poly human heart, smooth surface, soft colours, neutral background"
        )
        ok("fal.ai tripo3d", url)
        return True
    except Exception as e:  # noqa: BLE001
        fail("fal.ai tripo3d", f"{type(e).__name__}: {e}")
        return False


async def test_gradium_tts() -> bool:
    """Gradium is our primary TTS. Test Olivia (EN) voice."""
    try:
        audio = await synthesize_speech_gradium(
            "Hello, this is Calmami, your calm pre-surgery companion. Take a slow breath.", "en"
        )
        if len(audio) < 1000:
            raise ValueError(f"suspiciously small audio: {len(audio)} bytes")
        ok("gradium tts (olivia)", f"{len(audio)} bytes wav")
        return True
    except Exception as e:  # noqa: BLE001
        fail("gradium tts", f"{type(e).__name__}: {e}")
        return False


async def test_voice_roundtrip() -> bool:
    """Round-trip through the full voice stack: Gradium TTS → OpenAI Whisper STT."""
    try:
        phrase = "the patient companion is ready"
        audio = await synthesize_speech(phrase)
        text = await transcribe(audio, filename="probe.wav")
        if not text.strip():
            raise ValueError("empty transcription")
        ok("voice round-trip (tts→stt)", f"text={text!r}")
        return True
    except Exception as e:  # noqa: BLE001
        fail("voice round-trip", f"{type(e).__name__}: {e}")
        return False


async def main() -> int:
    settings = get_settings()
    if not settings.openai_api_key:
        print(f"{RED}Missing OPENAI_API_KEY in .env. Aborting.{RESET}")
        return 2

    print("Running smoketests against configured providers...\n")
    results = await asyncio.gather(
        test_tavily_search(),
        test_tavily_image(),
        test_openai_structured(),
        test_gradium_tts(),
        test_voice_roundtrip(),
        return_exceptions=True,
    )
    # fal is slow and pricey; run last and serially so we can ctrl-c before it.
    fal_ok = False
    if os.environ.get("SKIP_FAL"):
        print(f"{GREY}SKIP fal.ai tripo (SKIP_FAL set){RESET}")
        fal_ok = True
    else:
        fal_ok = await test_fal_tripo()

    results_bool = [r if isinstance(r, bool) else False for r in results] + [fal_ok]
    for r in results:
        if isinstance(r, Exception):
            traceback.print_exception(type(r), r, r.__traceback__)
    failed = sum(1 for r in results_bool if not r)
    print()
    if failed == 0:
        print(f"{GREEN}All smoketests passed.{RESET}")
        return 0
    print(f"{RED}{failed} smoketest(s) failed.{RESET}")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
