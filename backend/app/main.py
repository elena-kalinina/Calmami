"""FastAPI app. Routes:
    POST  /sessions               -> run the pipeline, persist, return QR
    GET   /sessions/{id}          -> full bundle for the patient app
    POST  /sessions/{id}/chat     -> grounded chat reply
    POST  /sessions/{id}/voice    -> audio in -> { transcript, answer, audio_b64 }
    GET   /sessions/{id}/qr.png   -> standalone QR image (handy for projection)
    GET   /healthz
"""
from __future__ import annotations

import base64
from typing import Any
from urllib.parse import unquote

import httpx

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from . import store
from .config import get_settings
from .llm import chat_answer
from .pipeline import run_pipeline
from .qr import make_qr_data_url
from .research import gather_research
from .schemas import (
    ChatRequest,
    ChatResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    SessionRecord,
)
from .voice import synthesize_speech, transcribe


def build_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Pre-Surgery AI Companion", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _3d_dir = Path(__file__).resolve().parents[1] / "3d_images"
    if _3d_dir.exists():
        app.mount("/3d_images", StaticFiles(directory=str(_3d_dir)), name="3d_images")

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/sessions", response_model=CreateSessionResponse)
    async def create_session(req: CreateSessionRequest) -> CreateSessionResponse:
        record = await run_pipeline(req)
        store.save(record)
        session_url = f"{settings.public_base_url.rstrip('/')}/session/{record.meta.session_id}"
        return CreateSessionResponse(
            session_id=record.meta.session_id,
            qr_data_url=make_qr_data_url(session_url),
            session_url=session_url,
        )

    @app.get("/sessions/{session_id}", response_model=SessionRecord)
    async def get_session(session_id: str) -> SessionRecord:
        record = store.load(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="session not found")
        return record

    @app.get("/sessions/{session_id}/qr.png")
    async def get_qr_png(session_id: str) -> Response:
        record = store.load(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="session not found")
        session_url = f"{settings.public_base_url.rstrip('/')}/session/{session_id}"
        data_url = make_qr_data_url(session_url)
        png_bytes = base64.b64decode(data_url.split(",", 1)[1])
        return Response(content=png_bytes, media_type="image/png")

    @app.post("/sessions/{session_id}/chat", response_model=ChatResponse)
    async def chat(session_id: str, req: ChatRequest) -> ChatResponse:
        record = store.load(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="session not found")
        # Re-fetch research for grounding. Cheap to cache later if needed.
        research = await gather_research(record.meta.procedure_label, record.meta.language)
        answer = await chat_answer(
            patient_name=record.meta.patient_name,
            procedure_label=record.meta.procedure_label,
            voice_persona_brief=record.bundle.voice_persona_brief,
            research_summary=research.summary,
            language=record.meta.language,
            history=req.history,
            question=req.question,
        )
        return ChatResponse(answer=answer)

    @app.post("/sessions/{session_id}/narrate")
    async def narrate(session_id: str, req: dict) -> dict[str, Any]:
        """TTS-only: convert text to speech for auto-narration of stage content."""
        record = store.load(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="session not found")
        text = req.get("text", "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="text is required")
        lang = record.meta.language
        audio_out = await synthesize_speech(text, language=lang)
        audio_mime = "audio/wav" if audio_out[:4] == b"RIFF" else "audio/mpeg"
        return {
            "audio_b64": base64.b64encode(audio_out).decode("ascii"),
            "audio_mime": audio_mime,
        }

    @app.post("/sessions/{session_id}/voice")
    async def voice(
        session_id: str,
        audio: UploadFile = File(...),
        history_json: str = Form("[]"),
    ) -> dict[str, Any]:
        import json
        record = store.load(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="session not found")
        audio_bytes = await audio.read()
        lang = record.meta.language
        transcript = await transcribe(audio_bytes, language=lang, filename=audio.filename or "input.webm")
        history = json.loads(history_json or "[]")
        from .schemas import ChatMessage
        history_typed = [ChatMessage.model_validate(h) for h in history]
        research = await gather_research(record.meta.procedure_label, lang)
        answer = await chat_answer(
            patient_name=record.meta.patient_name,
            procedure_label=record.meta.procedure_label,
            voice_persona_brief=record.bundle.voice_persona_brief,
            research_summary=research.summary,
            language=lang,
            history=history_typed,
            question=transcript,
            voice_mode=True,
        )
        audio_out = await synthesize_speech(answer, language=lang)
        # SLNG returns WAV (linear16); OpenAI returns mp3. Detect from content.
        audio_mime = "audio/wav" if audio_out[:4] == b"RIFF" else "audio/mpeg"
        return {
            "transcript": transcript,
            "answer": answer,
            "audio_b64": base64.b64encode(audio_out).decode("ascii"),
            "audio_mime": audio_mime,
        }

    @app.get("/proxy-image")
    async def proxy_image(url: str) -> Response:
        """Proxy external images to avoid hotlink-blocking (e.g. Cleveland Clinic 403 with Referer)."""
        target = unquote(url)
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            r = await client.get(target, headers={"User-Agent": "Mozilla/5.0 Calmami/1.0"})
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Upstream returned {r.status_code}")
        mime = r.headers.get("content-type", "image/jpeg").split(";")[0]
        return Response(content=r.content, media_type=mime)

    return app


app = build_app()
