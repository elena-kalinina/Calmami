"""Pydantic models. The SessionBundle is the keystone: one OpenAI call produces it."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


Language = Literal["en", "fr"]


class Stage(BaseModel):
    """One of the three patient-facing visual stages."""

    id: Literal["organ", "pathology", "surgery"]
    title: str = Field(description="Short patient-facing title, 2-5 words.")
    narration: str = Field(
        description=(
            "4-6 sentences, warm, second-person, addressed to the patient by name. "
            "No medical jargon without an inline plain-language gloss."
        )
    )
    three_d_prompt: str = Field(
        description=(
            "Text-to-3D prompt for fal.ai Tripo3D. Always in English (the model is "
            "tuned for English). Describe a single clean anatomical structure, "
            "stylised, soft colours, no text."
        )
    )
    support_image_query: str = Field(
        description=(
            "Tavily image search query for an authoritative anatomical reference. "
            "Always in English."
        )
    )
    glb_url: Optional[str] = Field(
        default=None,
        description="Filled in by the fal.ai stage of the pipeline.",
    )
    support_image_url: Optional[str] = Field(
        default=None,
        description="Filled in by the Tavily image search stage.",
    )


class SessionBundle(BaseModel):
    """Everything the patient app needs to render. Persisted per session."""

    patient_friendly_summary: str = Field(
        description="Two-sentence orientation. Calm, warm, second-person."
    )
    stages: list[Stage] = Field(
        description="Exactly three stages in order: organ, pathology, surgery.",
        min_length=3,
        max_length=3,
    )
    suggested_questions: list[str] = Field(
        description="4-6 questions the patient is likely to want to ask, phrased "
        "in the patient's voice.",
        min_length=4,
        max_length=6,
    )
    personal_note_html: str = Field(
        description=(
            "A short personal note 'from the care team'. Constrained HTML fragment, "
            "only the allowed tags: <p> <strong> <em> <ul> <li> <br>. Never include "
            "scripts, styles, links, or images."
        )
    )
    voice_persona_brief: str = Field(
        description=(
            "Instructions for the chat LLM and the TTS voice: tone, pace, register. "
            "E.g. 'Speak like a calm pre-op nurse who has done this thousands of "
            "times. Slow, warm, present-tense.'"
        )
    )
    medical_disclaimer: str = Field(
        description=(
            "One sentence, present-tense, second-person, in the session's language. "
            "Makes clear this is educational and does not replace the surgeon."
        )
    )


class SessionMeta(BaseModel):
    """Minimal metadata stored alongside a SessionBundle."""

    session_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    patient_name: str
    procedure_label: str = Field(description="Plain-language label e.g. 'Aortic valve replacement'.")
    scheduled_date: Optional[str] = None
    language: Language = "en"
    medical_note: str = Field(description="Original doctor input, kept for audit only.")


class SessionRecord(BaseModel):
    """What's persisted and what GET /sessions/:id returns."""

    meta: SessionMeta
    bundle: SessionBundle


class CreateSessionRequest(BaseModel):
    medical_note: str
    patient_name: str
    procedure_label: str
    scheduled_date: Optional[str] = None
    language: Language = "en"


class CreateSessionResponse(BaseModel):
    session_id: str
    qr_data_url: str
    session_url: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str


class ChatRequest(BaseModel):
    history: list[ChatMessage] = Field(default_factory=list)
    question: str


class ChatResponse(BaseModel):
    answer: str
