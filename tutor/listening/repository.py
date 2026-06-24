"""
听力语料仓库 —— 内置 JSON + 数据库用户语料合并查询。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

_BUILTIN_PATH = Path(__file__).resolve().parents[2] / "data" / "listening" / "builtin_corpus.json"


@dataclass
class CorpusQuestion:
    stem: str
    options: list[str]
    answer: int
    explanation_zh: str
    concept_code: str = "listening.detail"


@dataclass
class CorpusPassage:
    id: str
    title: str
    source: str
    source_label: str
    difficulty: float
    transcript: str
    questions: list[CorpusQuestion] = field(default_factory=list)
    audio_url: Optional[str] = None
    external_url: Optional[str] = None
    subtitle_cues: list[dict[str, Any]] = field(default_factory=list)
    owner_id: Optional[str] = None
    is_builtin: bool = True


def _parse_passage(raw: dict, *, is_builtin: bool = True, owner_id: str | None = None) -> CorpusPassage:
    questions = [
        CorpusQuestion(
            stem=q["stem"],
            options=q["options"],
            answer=int(q["answer"]),
            explanation_zh=q.get("explanation_zh", ""),
            concept_code=q.get("concept_code", "listening.detail"),
        )
        for q in raw.get("questions") or []
    ]
    return CorpusPassage(
        id=raw["id"],
        title=raw["title"],
        source=raw.get("source", "custom"),
        source_label=raw.get("source_label", raw.get("source", "custom")),
        difficulty=float(raw.get("difficulty", 0.5)),
        transcript=raw["transcript"],
        questions=questions,
        audio_url=raw.get("audio_url"),
        external_url=raw.get("external_url"),
        subtitle_cues=list(raw.get("subtitle_cues") or []),
        owner_id=owner_id or raw.get("owner_id"),
        is_builtin=is_builtin,
    )


def _load_builtin() -> list[CorpusPassage]:
    if not _BUILTIN_PATH.is_file():
        return []
    data = json.loads(_BUILTIN_PATH.read_text(encoding="utf-8"))
    return [_parse_passage(p, is_builtin=True) for p in data.get("passages", [])]


_BUILTIN_CACHE: list[CorpusPassage] | None = None


def builtin_passages() -> list[CorpusPassage]:
    global _BUILTIN_CACHE
    if _BUILTIN_CACHE is None:
        _BUILTIN_CACHE = _load_builtin()
    return _BUILTIN_CACHE


def _row_to_passage(row: dict) -> CorpusPassage:
    raw = {
        "id": row["id"],
        "title": row["title"],
        "source": row.get("source", "custom"),
        "source_label": row.get("source_label", "用户上传"),
        "difficulty": row.get("difficulty", 0.5),
        "transcript": row["transcript"],
        "audio_url": row.get("audio_url"),
        "external_url": row.get("external_url"),
        "subtitle_cues": row.get("subtitle_cues") or [],
        "questions": row.get("questions") or [],
        "owner_id": row.get("owner_id"),
    }
    return _parse_passage(raw, is_builtin=False, owner_id=row.get("owner_id"))


class CorpusRepository:
    def __init__(self, store=None):
        self.store = store

    def list_catalog(self, user_id: str | None = None) -> list[dict]:
        rows: list[dict] = []
        for p in builtin_passages():
            rows.append(self._summary(p))
        if self.store:
            for row in self.store.list_listening_corpus(user_id=user_id):
                p = _row_to_passage(row)
                rows.append(self._summary(p))
        return rows

    def get(self, corpus_id: str, user_id: str | None = None) -> Optional[CorpusPassage]:
        for p in builtin_passages():
            if p.id == corpus_id:
                return p
        if self.store:
            row = self.store.get_listening_corpus(corpus_id)
            if row and (row.get("owner_id") is None or row.get("owner_id") == user_id or user_id):
                return _row_to_passage(row)
        return None

    def for_difficulty(self, difficulty: float, exclude: set[str] | None = None) -> list[CorpusPassage]:
        exclude = exclude or set()
        all_p = [p for p in builtin_passages() if p.id not in exclude]
        if self.store:
            for row in self.store.list_listening_corpus():
                p = _row_to_passage(row)
                if p.id not in exclude:
                    all_p.append(p)
        return sorted(all_p, key=lambda p: abs(p.difficulty - difficulty))

    def save_user_corpus(self, user_id: str, data: dict) -> str:
        if not self.store:
            raise RuntimeError("语料存储未配置")
        row = {
            "id": data.get("id"),
            "owner_id": user_id,
            "title": data["title"],
            "source": data.get("source", "custom"),
            "source_label": data.get("source_label", "我的语料"),
            "difficulty": float(data.get("difficulty", 0.5)),
            "transcript": data["transcript"],
            "audio_url": data.get("audio_url"),
            "external_url": data.get("external_url"),
            "subtitle_cues": data.get("subtitle_cues") or [],
            "questions": data.get("questions") or [],
        }
        return self.store.save_listening_corpus(row)

    def delete_user_corpus(self, user_id: str, corpus_id: str) -> bool:
        if not self.store:
            return False
        return self.store.delete_listening_corpus(corpus_id, user_id)

    def update_audio_url(self, user_id: str, corpus_id: str, audio_url: str) -> bool:
        if not self.store:
            return False
        return self.store.update_listening_corpus_audio(corpus_id, user_id, audio_url)

    @staticmethod
    def _summary(p: CorpusPassage) -> dict:
        return {
            "id": p.id,
            "title": p.title,
            "source": p.source,
            "source_label": p.source_label,
            "difficulty": p.difficulty,
            "question_count": len(p.questions),
            "excerpt": p.transcript[:120] + ("…" if len(p.transcript) > 120 else ""),
            "audio_url": p.audio_url,
            "external_url": p.external_url,
            "has_subtitles": bool(p.subtitle_cues),
            "is_builtin": p.is_builtin,
            "owner_id": p.owner_id,
        }
