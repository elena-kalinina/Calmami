"""OpenAI calls: structured synthesis + chat. Voice STT/TTS lives in voice.py."""
from __future__ import annotations

import asyncio

from openai import AsyncOpenAI

from .config import get_settings
from .prompts import (
    SYNTHESIS_SYSTEM_PROMPT,
    build_chat_system_prompt,
    build_synthesis_user_prompt,
)
from .schemas import ChatMessage, Language, SessionBundle


def _client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=get_settings().openai_api_key)


async def synthesize_bundle(
    *,
    patient_name: str,
    procedure_label: str,
    medical_note: str,
    research_summary: str,
    language: Language,
) -> SessionBundle:
    """One structured-output call. Retries once on validation error."""
    client = _client()
    settings = get_settings()
    user = build_synthesis_user_prompt(
        patient_name=patient_name,
        procedure_label=procedure_label,
        medical_note=medical_note,
        research_summary=research_summary,
        language=language,
    )
    messages = [
        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]

    last_err: Exception | None = None
    for attempt in range(2):
        try:
            completion = await client.beta.chat.completions.parse(
                model=settings.openai_synthesis_model,
                messages=messages,
                response_format=SessionBundle,
                temperature=0.6,
            )
            parsed = completion.choices[0].message.parsed
            if parsed is None:
                raise ValueError("OpenAI returned no parsed content")
            return parsed
        except Exception as e:  # noqa: BLE001
            last_err = e
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your previous response failed validation: {e}. "
                        "Return a valid SessionBundle now."
                    ),
                }
            )
    assert last_err is not None
    raise last_err


async def chat_answer(
    *,
    patient_name: str,
    procedure_label: str,
    voice_persona_brief: str,
    research_summary: str,
    language: Language,
    history: list[ChatMessage],
    question: str,
    voice_mode: bool = False,
) -> str:
    client = _client()
    settings = get_settings()
    system_prompt = build_chat_system_prompt(
        patient_name=patient_name,
        procedure_label=procedure_label,
        voice_persona_brief=voice_persona_brief,
        research_summary=research_summary,
        language=language,
    )
    if voice_mode:
        system_prompt += (
            "\n\nVOICE MODE: your answer will be read aloud by a TTS voice. "
            "Respond in 2 sentences maximum. No lists, no markdown, no parentheses. "
            "Warm, flowing prose only."
        )
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    for m in history:
        messages.append({"role": m.role, "content": m.text})
    messages.append({"role": "user", "content": question})

    completion = await client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=messages,
        temperature=0.7,
        max_tokens=400 if not voice_mode else 120,
    )
    return completion.choices[0].message.content or ""


async def synthesize_bundle_sync_for_smoketest(*args, **kwargs) -> SessionBundle:
    """Convenience for the smoketest script, mirrors synthesize_bundle."""
    return await synthesize_bundle(*args, **kwargs)


def run_async(coro):
    """Tiny helper for CLI scripts; FastAPI handlers should await directly."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    return loop.run_until_complete(coro)
