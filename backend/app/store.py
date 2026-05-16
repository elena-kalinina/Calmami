"""Session persistence. JSON files by default; SQLite via sqlmodel if STORE_BACKEND=sqlite."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable

from .config import get_settings
from .schemas import SessionRecord


def _sessions_dir() -> Path:
    """Resolve session storage dir. Env var SESSIONS_DIR overrides the default.

    Default: <backend>/data/sessions   (writable by uvicorn regardless of CWD).
    Pre-baked demo cases live in <project-root>/cases/ — those are read-only.
    """
    override = os.environ.get("SESSIONS_DIR")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[1] / "data" / "sessions"


def _prebaked_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "cases"


SESSIONS_DIR = _sessions_dir()
CASES_DIR = _prebaked_dir()


def _ensure_dirs() -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


def _path_for(session_id: str) -> Path:
    return SESSIONS_DIR / f"{session_id}.json"


def save(record: SessionRecord) -> None:
    _ensure_dirs()
    path = _path_for(record.meta.session_id)
    path.write_text(record.model_dump_json(indent=2), encoding="utf-8")


def load(session_id: str) -> SessionRecord | None:
    path = _path_for(session_id)
    if not path.exists():
        # Also try the pre-baked case folder (top-level JSON files in /cases).
        candidate = CASES_DIR / f"{session_id}.json"
        if candidate.exists():
            return SessionRecord.model_validate_json(candidate.read_text(encoding="utf-8"))
        return None
    return SessionRecord.model_validate_json(path.read_text(encoding="utf-8"))


def list_ids() -> Iterable[str]:
    _ensure_dirs()
    for p in SESSIONS_DIR.glob("*.json"):
        yield p.stem
    for p in CASES_DIR.glob("*.json"):
        if p.parent == CASES_DIR:
            yield p.stem
