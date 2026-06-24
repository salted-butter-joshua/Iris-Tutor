"""LangGraph 状态定义。"""
from __future__ import annotations

from typing import Any, Literal, Optional, TypedDict


class PracticeState(TypedDict, total=False):
    user_id: str
    session_id: str
    skill: str
    difficulty: float
    n_total: int
    n_answered: int
    items: list[dict[str, Any]]
    current_index: int
    current_item_id: str
    current_payload: dict[str, Any]
    last_result: Optional[dict[str, Any]]
    phase: Literal["generating", "ready", "feedback", "done"]
    error: Optional[str]
    listening_mode: Optional[str]
    listening_source: Optional[str]
    corpus_id: Optional[str]


class ChatState(TypedDict, total=False):
    user_id: str
    history: list[dict[str, str]]
    user_message: str
    reply_en: str
    correction: Optional[dict[str, str]]
    suggest_break: bool
