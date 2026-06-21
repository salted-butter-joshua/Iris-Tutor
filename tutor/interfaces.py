"""
interfaces —— 地基。用 Protocol 定义所有"接缝",让各组件互不依赖实现。
v0 的实现类(SqliteStore / LeitnerScheduler / AnthropicLLM / GrammarPlugin / Teacher)
都按这里的形状来;后续换实现(Postgres、tool-use、新题型)只要仍满足 Protocol,上层就不动。

预留(后续期次)的接口在文件末尾:AbilityModel / Embedder / Retriever /
AffectEstimator / CurriculumPlanner —— 续做时填它们,接进 engine/cli 对应位置即可。
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Protocol, runtime_checkable

from .contracts import (
    Affect,
    GenerateRequest,
    GeneratedItem,
    GradeRequest,
    GradeResult,
    Skill,
    TeacherTurn,
    TeacherTurnRequest,
)


# ---------- 已实装(V0) ----------
@runtime_checkable
class LLMClient(Protocol):
    """唯一与模型通信的接缝。返回已解析的 JSON dict。"""
    def complete(self, *, system: str, messages: list[dict],
                 schema: Optional[dict] = None) -> dict: ...


@runtime_checkable
class ActivityPlugin(Protocol):
    """一个题型:出题(可用 LLM)+ 判分(尽量确定性)。"""
    skill: Skill

    def generate(self, req: GenerateRequest) -> list[GeneratedItem]: ...
    def grade(self, req: GradeRequest) -> GradeResult: ...
    def to_search_text(self, item_payload: dict) -> str: ...


@runtime_checkable
class Scheduler(Protocol):
    """SRS 调度(纯函数,无副作用)。"""
    def first_schedule(self) -> tuple[int, datetime]: ...
    def on_review(self, box: int, remembered: bool) -> tuple[int, datetime]: ...
    def is_due(self, next_review: datetime, now: datetime) -> bool: ...


@runtime_checkable
class Teacher(Protocol):
    def respond(self, req: TeacherTurnRequest) -> TeacherTurn: ...


@runtime_checkable
class Store(Protocol):
    """持久层。所有方法都带 user_id 作用域;attempts 只追加。"""
    def ensure_user(self, handle: str) -> str: ...

    def get_ability(self, user_id: str, scope_type: str, scope_key: str) -> float: ...
    def set_ability(self, user_id: str, scope_type: str, scope_key: str, ability: float) -> None: ...

    def save_item(self, item: dict) -> str: ...
    def get_item(self, item_id: str) -> dict: ...
    def list_items(
        self,
        user_id: str,
        *,
        skill: Optional[str] = None,
        concept_code: Optional[str] = None,
        q: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict], int]: ...

    def log_attempt(self, user_id: str, attempt: dict) -> str: ...
    def recent_attempts(self, user_id: str, n: int) -> list[dict]: ...

    def upsert_error(self, user_id: str, error: dict) -> None: ...
    def due_errors(self, user_id: str, now: datetime, limit: int) -> list[dict]: ...
    def update_error_schedule(self, error_id: str, box: int, next_review: datetime) -> None: ...
    def all_errors(self, user_id: str) -> list[dict]: ...

    def save_session(self, user_id: str, session: dict) -> str: ...
    def load_session(self, session_id: str) -> dict: ...


# ---------- 预留(后续期次) ----------
@runtime_checkable
class AbilityModel(Protocol):
    """自适应难度(Elo/IRT)。从 attempts 重算能力,据此选难度。"""
    def select_difficulty(self, user_id: str, skill: Skill) -> float: ...
    def update(self, user_id: str, skill: Skill, item_difficulty: float, correct: bool) -> float: ...


@runtime_checkable
class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


@runtime_checkable
class Retriever(Protocol):
    """语义检索过去题/错题(items.search_text 已预留)。"""
    def search(self, user_id: str, query: str, k: int) -> list[dict]: ...


@runtime_checkable
class AffectEstimator(Protocol):
    """从作答信号(latency 等)估计情绪;attempts 已留 latency_ms/affect_snapshot。"""
    def estimate(self, signals: dict) -> Affect: ...


@runtime_checkable
class CurriculumPlanner(Protocol):
    """课程规划:给一节课/一段时间排练习计划。sessions 表已预留。"""
    def plan(self, user_id: str) -> list[dict]: ...
