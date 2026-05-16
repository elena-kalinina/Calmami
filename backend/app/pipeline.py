"""End-to-end orchestrator. Tavily -> OpenAI -> fal.ai, with image fan-out."""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

from .llm import synthesize_bundle
from .research import find_image, gather_research
from .schemas import (
    CreateSessionRequest,
    Language,
    SessionBundle,
    SessionMeta,
    SessionRecord,
)
from .three_d import generate_glbs_parallel


async def run_pipeline(req: CreateSessionRequest) -> SessionRecord:
    """The whole flow. Tavily and the three fal jobs run in parallel where possible."""
    research = await gather_research(req.procedure_label, req.language)
    bundle: SessionBundle = await synthesize_bundle(
        patient_name=req.patient_name,
        procedure_label=req.procedure_label,
        medical_note=req.medical_note,
        research_summary=research.summary,
        language=req.language,
    )

    glb_prompts = [s.three_d_prompt for s in bundle.stages]
    image_queries = [s.support_image_query for s in bundle.stages]

    glb_task = asyncio.create_task(generate_glbs_parallel(glb_prompts))
    image_tasks = [asyncio.create_task(find_image(q)) for q in image_queries]

    glb_urls = await glb_task
    image_urls = await asyncio.gather(*image_tasks)

    for stage, glb_url, image_url in zip(bundle.stages, glb_urls, image_urls):
        stage.glb_url = glb_url
        stage.support_image_url = image_url

    session_id = uuid.uuid4().hex[:10]
    meta = SessionMeta(
        session_id=session_id,
        created_at=datetime.now(timezone.utc),
        patient_name=req.patient_name,
        procedure_label=req.procedure_label,
        scheduled_date=req.scheduled_date,
        language=req.language,
        medical_note=req.medical_note,
    )
    return SessionRecord(meta=meta, bundle=bundle)


async def run_pipeline_dry(
    *,
    medical_note: str,
    patient_name: str,
    procedure_label: str,
    language: Language = "en",
) -> SessionRecord:
    """Same as run_pipeline but with a convenience signature for scripts."""
    return await run_pipeline(
        CreateSessionRequest(
            medical_note=medical_note,
            patient_name=patient_name,
            procedure_label=procedure_label,
            language=language,
        )
    )
