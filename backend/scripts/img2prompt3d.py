#!/usr/bin/env python3
"""
img2prompt3d.py  — Vision-guided 3D model regeneration.

Workflow:
  1. Download the stage's support_image_url
  2. Send it to GPT-4o vision with a prompt-engineering system message
  3. Receive a Tripo3D-ready prompt (<35 words, educational low-poly aesthetic)
  4. Call fal.ai to generate the GLB
  5. Patch the session JSON in-place

Usage:
  cd backend
  python scripts/img2prompt3d.py <session_id> <stage_id>

  stage_id is one of: organ | pathology | surgery

Examples:
  python scripts/img2prompt3d.py 6db9f9c77c pathology   # knee OA
  python scripts/img2prompt3d.py b3d2747691 surgery     # brain post-op
  python scripts/img2prompt3d.py cdac0156bf pathology   # heart clogged artery
"""
from __future__ import annotations

import asyncio
import base64
import json
import sys
from pathlib import Path

import httpx

# Make app importable when running from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.three_d import _generate_glb_safe  # uses retry wrapper

SESSIONS_DIR = Path(__file__).resolve().parents[1] / "data" / "sessions"

STAGE_CONTEXT = {
    "organ":     "a healthy anatomical structure in good condition",
    "pathology": "a medical condition, disease, or injury affecting this anatomy — show the abnormality clearly",
    "surgery":   "the anatomy AFTER surgical repair or treatment — show the healed/repaired structure, NOT instruments",
}

VISION_SYSTEM = """\
You generate prompts for a medical 3D model generator (Tripo3D / fal.ai).

Rules:
- Under 35 words
- Start with the exact anatomical structure name (e.g. "human knee cartilage", "frontal lobe")
- Describe what makes it visually distinct or pathological — focus on the anatomy, not any procedure
- Target aesthetic: educational low-poly 3D illustration, smooth rounded surfaces, soft warm pastel colours \
(cream, sage, terracotta, sky blue), clean neutral background, studio lighting, slightly stylised
- Do NOT mention surgical instruments, drapes, doctors, or procedures
- Reply with ONLY the prompt text — no quotes, no commentary
"""


async def _image_to_b64(url: str) -> tuple[str, str]:
    """Download an image URL and return (base64_string, mime_type).
    Raises ValueError if the URL does not return an actual image content-type.
    """
    async with httpx.AsyncClient(timeout=25, follow_redirects=True) as client:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0 Calmami/1.0"})
        r.raise_for_status()
    mime = r.headers.get("content-type", "").split(";")[0].strip()
    if not mime.startswith("image/"):
        raise ValueError(f"URL did not return an image (got '{mime}'): {url}")
    return base64.b64encode(r.content).decode(), mime


async def vision_prompt(image_url: str, stage_id: str) -> str:
    """Ask GPT-4o vision to create a Tripo3D prompt from the given image."""
    from openai import AsyncOpenAI

    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    b64, mime = await _image_to_b64(image_url)
    context = STAGE_CONTEXT.get(stage_id, "an anatomical structure")

    resp = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": VISION_SYSTEM},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    {
                        "type": "text",
                        "text": (
                            f"This image shows {context}. "
                            "Write the 3D model prompt for this exact anatomy."
                        ),
                    },
                ],
            },
        ],
        max_tokens=80,
    )
    return resp.choices[0].message.content.strip().strip('"').strip("'")


async def patch(session_id: str, stage_id: str) -> None:
    path = SESSIONS_DIR / f"{session_id}.json"
    if not path.exists():
        print(f"[ERROR] session not found: {path}")
        sys.exit(1)

    data = json.loads(path.read_text())
    stages = data["bundle"]["stages"]
    stage = next((s for s in stages if s.get("id") == stage_id), None)
    if stage is None:
        ids = [s.get("id") for s in stages]
        print(f"[ERROR] stage '{stage_id}' not found. Available: {ids}")
        sys.exit(1)

    img_url = stage.get("support_image_url", "")
    if not img_url:
        print("[ERROR] stage has no support_image_url")
        sys.exit(1)

    print(f"  Image : {img_url}")
    print("  Asking GPT-4o vision for 3D prompt …")
    prompt = await vision_prompt(img_url, stage_id)
    print(f"  Prompt: {prompt}")

    print("  Generating GLB (fal.ai Tripo3D) …")
    glb_url = await _generate_glb_safe(prompt)
    if not glb_url:
        print("[ERROR] GLB generation failed even with retry")
        sys.exit(1)
    print(f"  GLB   : {glb_url}")

    stage["three_d_prompt"] = prompt
    stage["glb_url"] = glb_url
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"  ✓ Patched {session_id}/{stage_id}")


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    session_id, stage_id = sys.argv[1], sys.argv[2]
    print(f"img2prompt3d  session={session_id}  stage={stage_id}")
    asyncio.run(patch(session_id, stage_id))


if __name__ == "__main__":
    main()
