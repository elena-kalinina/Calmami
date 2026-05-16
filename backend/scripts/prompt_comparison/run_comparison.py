#!/usr/bin/env python3
"""
Compare gpt-5.1 vs gpt-5.5 for 3D prompt generation on all three pathology stages.
Generates GLBs and writes a summary JSON — does NOT touch any session file.

Output: backend/scripts/prompt_comparison/<model>_<case>.json
"""
from __future__ import annotations

import asyncio
import base64
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.config import get_settings
from app.three_d import _generate_glb_safe

OUT_DIR = Path(__file__).parent

CASES = [
    {
        "name": "knee_pathology",
        "image_url": "https://my.clevelandclinic.org/-/scassets/Images/org/health/articles/knee-osteoarthritis",
        "context": "osteoarthritic damaged knee — bone-on-bone, eroded cartilage, bone spurs",
    },
    {
        "name": "heart_pathology",
        "image_url": "https://my.clevelandclinic.org/-/scassets/images/org/health/articles/16898-coronary-artery-disease",
        "context": "coronary artery disease — plaque build-up narrowing artery lumen, blocked blood flow",
    },
    {
        "name": "brain_pathology",
        "image_url": "https://my.clevelandclinic.org/-/scassets/images/org/health/articles/17858-meningioma",
        "context": "frontal lobe meningioma — benign tumour mass pressing on brain cortex",
    },
]

MODELS = ["gpt-5.1", "gpt-5.5"]

SYSTEM = """\
You are an expert medical illustrator and 3D prompt engineer for Tripo3D (fal.ai).
You generate prompts for educational low-poly 3D anatomical models.

Rules:
- Under 35 words
- Start with the exact anatomical structure name
- Be highly specific about the pathological feature visible (erosion, blockage, mass, etc.)
- Target aesthetic: educational low-poly 3D, smooth rounded surfaces, soft warm pastel colours \
(cream, sage, terracotta, sky blue), clean neutral background, studio lighting
- Do NOT mention surgical instruments, procedures, or people
- Reply ONLY with the prompt — no quotes, no explanation
"""


async def _fetch_image(url: str) -> tuple[str, str]:
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0 Calmami/1.0"})
        r.raise_for_status()
    mime = r.headers.get("content-type", "image/jpeg").split(";")[0].strip()
    if not mime.startswith("image/"):
        raise ValueError(f"Not an image: {mime}")
    return base64.b64encode(r.content).decode(), mime


async def run_one(model: str, case: dict) -> dict:
    from openai import AsyncOpenAI
    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    print(f"  [{model}] {case['name']} — fetching image…")
    b64, mime = await _fetch_image(case["image_url"])

    print(f"  [{model}] {case['name']} — asking vision…")
    resp = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                {"type": "text", "text": (
                    f"This image shows {case['context']}. "
                    "Generate the optimal 3D model prompt for this exact pathology."
                )},
            ]},
        ],
        max_completion_tokens=80,
    )
    prompt = resp.choices[0].message.content.strip().strip('"').strip("'")
    print(f"  [{model}] {case['name']} prompt: {prompt}")

    print(f"  [{model}] {case['name']} — generating GLB…")
    glb_url = await _generate_glb_safe(prompt)
    print(f"  [{model}] {case['name']} GLB: {glb_url or 'FAILED'}")

    result = {
        "model": model,
        "case": case["name"],
        "image_url": case["image_url"],
        "prompt": prompt,
        "glb_url": glb_url or "",
    }
    out_path = OUT_DIR / f"{model.replace('.', '_')}_{case['name']}.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"  [{model}] {case['name']} → saved {out_path.name}")
    return result


async def main() -> None:
    tasks = [run_one(model, case) for model in MODELS for case in CASES]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    print("\n=== SUMMARY ===")
    for r in results:
        if isinstance(r, Exception):
            print(f"  ERROR: {r}")
        else:
            status = "✓" if r["glb_url"] else "✗"
            print(f"  {status} {r['model']:8}  {r['case']:20}  {r['prompt'][:60]}")


if __name__ == "__main__":
    asyncio.run(main())
