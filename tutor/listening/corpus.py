"""听力语料 —— 兼容层，请使用 repository.CorpusRepository。"""
from __future__ import annotations

from typing import Optional

from .repository import CorpusPassage, CorpusRepository, builtin_passages


def list_corpus() -> list[dict]:
    return CorpusRepository().list_catalog()


def get_corpus(corpus_id: str) -> Optional[CorpusPassage]:
    return CorpusRepository().get(corpus_id)


def corpus_for_difficulty(difficulty: float, exclude: set[str] | None = None) -> list[CorpusPassage]:
    return CorpusRepository().for_difficulty(difficulty, exclude)
