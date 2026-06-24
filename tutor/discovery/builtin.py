"""Discover 内置候选 —— 保证各题型均有内容。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import repository as repo

_BUILTIN_PATH = Path(__file__).resolve().parents[2] / "data" / "discover" / "builtin_candidates.json"

DISCOVER_SKILLS = ("grammar", "listening", "reading", "writing", "speaking", "vocab")


def load_builtin() -> list[dict]:
    if not _BUILTIN_PATH.is_file():
        return []
    data = json.loads(_BUILTIN_PATH.read_text(encoding="utf-8"))
    return list(data.get("candidates") or [])


def upsert_builtin_candidates(store: Any) -> int:
    """按 concept_code+skill 幂等写入内置候选。"""
    repo.ensure_schema(store)
    inserted = 0
    for row in load_builtin():
        if repo.upsert_candidate(
            store,
            concept_code=row["concept_code"],
            skill=row["skill"],
            difficulty=float(row.get("difficulty", 0.5)),
            title=row["title"],
            summary=row.get("summary", ""),
            catalog_label=row.get("catalog_label", row["concept_code"]),
            stage="published",
            created_by=None,
        ):
            inserted += 1
    return inserted


def skills_with_counts(store: Any) -> dict[str, int]:
    repo.ensure_schema(store)
    counts = {s: 0 for s in DISCOVER_SKILLS}
    rows = repo.list_candidates(store, stage="published", limit=500)
    for r in rows:
        sk = r.get("skill")
        if sk in counts:
            counts[sk] += 1
    return counts
