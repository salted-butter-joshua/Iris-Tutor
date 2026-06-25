"""FastAPI 依赖注入。"""
from __future__ import annotations

import os
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..ability import EloAbilityModel
from ..llm import MiniMaxLLM
from ..plugins.grammar import GrammarPlugin
from ..plugins.listening import ListeningPlugin
from ..plugins.reading import ReadingPlugin
from ..plugins.registry import Registry
from ..plugins.writing import WritingPlugin
from ..scheduler import LeitnerScheduler
from ..store_factory import get_store_instance, reset_store
from ..teacher import Teacher
from ..speech import STTService, PronunciationService
from ..tts import TTSService
from .auth import decode_token

security = HTTPBearer(auto_error=False)

_scheduler: LeitnerScheduler | None = None
_registry: Registry | None = None
_llm: MiniMaxLLM | None = None
_tts: TTSService | None = None
_stt: STTService | None = None
_pronunciation: PronunciationService | None = None


def get_store():
    return get_store_instance()


def get_scheduler() -> LeitnerScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = LeitnerScheduler()
    return _scheduler


def get_llm() -> MiniMaxLLM:
    global _llm
    if _llm is None:
        mock = os.environ.get("TUTOR_MOCK_LLM", "")
        if mock.lower() in ("1", "true", "yes") or os.environ.get("TUTOR_USE_LLM") == "0":
            from ..mock_llm import MockLLM
            _llm = MockLLM()  # type: ignore[assignment]
        else:
            _llm = MiniMaxLLM()
    return _llm


def get_stt() -> STTService:
    global _stt
    if _stt is None:
        _stt = STTService()
    return _stt


def get_pronunciation(store=Depends(get_store)) -> PronunciationService:
    global _pronunciation
    if _pronunciation is None:
        _pronunciation = PronunciationService(store=store)
    return _pronunciation


def get_tts() -> TTSService:
    global _tts
    if _tts is None:
        _tts = TTSService()
    return _tts


def get_registry() -> Registry:
    global _registry
    if _registry is None:
        reg = Registry()
        llm = get_llm()
        reg.register(GrammarPlugin(llm))
        reg.register(ReadingPlugin(llm))
        reg.register(ListeningPlugin(llm, get_tts(), get_store()))
        reg.register(WritingPlugin(llm))
        _registry = reg
    return _registry


def set_registry(reg: Registry) -> None:
    """测试 / 注入 mock LLM 时使用。"""
    global _registry
    _registry = reg


def get_ability(store=Depends(get_store)) -> EloAbilityModel:
    return EloAbilityModel(store)


def get_teacher() -> Teacher:
    return Teacher(get_llm())


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    store=Depends(get_store),
) -> dict:
    if not creds or not creds.credentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "未登录")
    payload = decode_token(creds.credentials)
    if not payload or not payload.get("sub"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "无效令牌")
    user = store.get_user(payload["sub"])
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "用户不存在")
    return user


__all__ = [
    "get_store",
    "get_scheduler",
    "get_llm",
    "get_tts",
    "get_registry",
    "set_registry",
    "get_ability",
    "get_teacher",
    "get_current_user",
    "reset_store",
]
