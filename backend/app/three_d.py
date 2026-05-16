"""fal.ai Tripo3D wrapper. Returns GLB URLs for <model-viewer>.

Model: tripo3d/h3.1/text-to-3d (confirmed from fal.ai catalog).
The H3.1 text-to-3D endpoint returns a `model_mesh.url` pointing to a GLB file.
We also try a few older response shapes in case the slug changes.
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

import fal_client

from .config import get_settings


def _ensure_fal_env() -> None:
    """fal_client reads FAL_KEY from the environment; sync it from our config."""
    settings = get_settings()
    if settings.fal_key and not os.environ.get("FAL_KEY"):
        os.environ["FAL_KEY"] = settings.fal_key


async def generate_glb(prompt: str) -> str:
    """Run a text-to-3D job and return a GLB URL."""
    _ensure_fal_env()
    settings = get_settings()

    def _run() -> dict[str, Any]:
        return fal_client.subscribe(
            settings.fal_tripo_model,
            arguments={"prompt": prompt},
            with_logs=False,
        )

    result = await asyncio.to_thread(_run)

    # H3.1 text-to-3D primary shape: {"model_mesh": {"url": "https://..."}}
    if isinstance(result, dict):
        mesh = result.get("model_mesh")
        if isinstance(mesh, dict) and mesh.get("url"):
            return mesh["url"]
        # Fallback shapes from older Tripo versions
        for key in ("glb_url", "url", "output"):
            val = result.get(key)
            if isinstance(val, str) and val.startswith("http"):
                return val
            if isinstance(val, dict) and val.get("url"):
                return val["url"]

    raise RuntimeError(
        f"Cannot find GLB URL in fal.ai response for model "
        f"'{settings.fal_tripo_model}': {result!r}"
    )


async def _generate_glb_safe(prompt: str) -> str:
    """generate_glb with one retry on a simpler prompt, then empty string on failure."""
    try:
        return await generate_glb(prompt)
    except Exception:
        # Retry with the first clause only (before any comma) — strips procedure
        # details that sometimes trigger downstream_service_error in Tripo3D.
        short = prompt.split(",")[0].strip()
        if short and short != prompt:
            try:
                return await generate_glb(short)
            except Exception:
                pass
    return ""


async def generate_glbs_parallel(prompts: list[str]) -> list[str]:
    """Generate all three stage GLBs in parallel.

    Per-GLB failures are non-fatal — returns an empty string for that slot
    so the frontend can fall back to a 2D image or skip the viewer.
    """
    return list(await asyncio.gather(*(_generate_glb_safe(p) for p in prompts)))
