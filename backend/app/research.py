"""Tavily wrapper. Two calls per session: text search (3 queries merged) and image search."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from tavily import TavilyClient

from .config import get_settings
from .prompts import TRUSTED_MEDICAL_DOMAINS, build_tavily_queries
from .schemas import Language


@dataclass
class ResearchBundle:
    summary: str  # concatenated, source-tagged snippets to feed the LLM
    sources: list[dict[str, Any]] = field(default_factory=list)
    images: list[str] = field(default_factory=list)


def _client() -> TavilyClient:
    return TavilyClient(api_key=get_settings().tavily_api_key)


def _run_text_searches_sync(procedure_label: str, language: Language) -> tuple[str, list[dict[str, Any]]]:
    client = _client()
    queries = build_tavily_queries(procedure_label, language)
    summaries: list[str] = []
    all_sources: list[dict[str, Any]] = []
    for q in queries:
        result = client.search(
            query=q,
            search_depth="advanced",
            max_results=4,
            include_domains=TRUSTED_MEDICAL_DOMAINS,
            include_answer=True,
        )
        answer = result.get("answer") or ""
        if answer:
            summaries.append(f"[{q}]\n{answer}")
        for item in result.get("results", []) or []:
            all_sources.append(
                {
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "content": item.get("content"),
                }
            )
            snippet = (item.get("content") or "").strip()
            if snippet:
                summaries.append(f"- ({item.get('url')}) {snippet[:600]}")
    return "\n\n".join(summaries), all_sources


def _run_image_search_sync(query: str) -> list[str]:
    client = _client()
    result = client.search(
        query=query,
        search_depth="basic",
        max_results=4,
        include_domains=TRUSTED_MEDICAL_DOMAINS,
        include_images=True,
    )
    images = result.get("images") or []
    # Tavily image search returns either list[str] of URLs or list[{"url":...}]; normalise.
    urls: list[str] = []
    for entry in images:
        if isinstance(entry, str):
            urls.append(entry)
        elif isinstance(entry, dict) and entry.get("url"):
            urls.append(entry["url"])
    return urls


async def gather_research(procedure_label: str, language: Language) -> ResearchBundle:
    """Run Tavily off the event loop to avoid blocking FastAPI."""
    summary, sources = await asyncio.to_thread(_run_text_searches_sync, procedure_label, language)
    return ResearchBundle(summary=summary, sources=sources, images=[])


async def find_image(query: str) -> str | None:
    urls = await asyncio.to_thread(_run_image_search_sync, query)
    return urls[0] if urls else None
