"""API Pydantic 模型 —— 前后端契约。"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    handle: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=4, max_length=128)


class LoginRequest(BaseModel):
    handle: str
    password: str


class UserOut(BaseModel):
    id: str
    handle: str
    level: str = "B1"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PracticeStartRequest(BaseModel):
    n: int = Field(default=5, ge=1, le=20)
    skill: str = Field(default="grammar")


class AudioOut(BaseModel):
    url: str
    voice: Optional[str] = None
    speed: float = 1.0
    duration_ms: Optional[int] = None


class QuestionPayload(BaseModel):
    stem: str
    options: list[str]
    answer: Optional[int] = None
    explanation_zh: Optional[str] = None
    passage: Optional[str] = None
    # 听力:transcript 仅在无音频(降级)时下发,供前端 Web Speech 朗读;有音频则不下发以防剧透。
    transcript: Optional[str] = None
    audio: Optional[AudioOut] = None
    # 写作:guidance 中文要求,min_words 建议词数(options 为空表示主观题,前端渲染文本框)。
    guidance: Optional[str] = None
    min_words: Optional[int] = None


class QuestionOut(BaseModel):
    item_id: str
    payload: QuestionPayload
    index: int
    total: int
    difficulty: float
    skill: str = "grammar"


class PracticeStartResponse(BaseModel):
    session_id: str
    question: QuestionOut


class AnswerRequest(BaseModel):
    # 选择题:answer(0–3 下标);写作等主观题:answer_text(自由文本)。
    answer: Optional[int] = Field(default=None, ge=0, le=3)
    answer_text: Optional[str] = None
    latency_ms: int = Field(default=0, ge=0)


class ErrorOut(BaseModel):
    original: str
    correction: str
    error_type: str = ""
    note_zh: str = ""


class GradeOut(BaseModel):
    is_correct: Optional[bool]
    score: Optional[float] = None
    comment_zh: str = ""
    errors: list[ErrorOut] = Field(default_factory=list)
    correct_index: Optional[int] = None


class PracticeAnswerResponse(BaseModel):
    result: GradeOut
    done: bool
    next_question: Optional[QuestionOut] = None
    stats: Optional[dict[str, Any]] = None


class ReviewItemOut(BaseModel):
    id: str
    skill: str
    error_type: Optional[str] = None
    your_answer: Optional[str] = None
    correct_answer: str
    explanation_zh: Optional[str] = None
    box: int


class ReviewSubmitRequest(BaseModel):
    remembered: bool


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict[str, str]] = Field(default_factory=list)


class CorrectionOut(BaseModel):
    original: str
    better: str
    note_zh: str


class ChatResponse(BaseModel):
    reply_en: str
    correction: Optional[CorrectionOut] = None
    suggest_break: bool = False
    history: list[dict[str, str]]


class StatsOut(BaseModel):
    answered: int
    correct: int
    accuracy: float
    errors_total: int
    errors_due: int
    mastered: int
    ability_grammar: float = 0.5
    ability_listening: float = 0.5
    ability_speaking: float = 0.5
    ability_reading: float = 0.5
    ability_writing: float = 0.5


class ItemSummaryOut(BaseModel):
    id: str
    skill: str
    difficulty: float
    concept_code: Optional[str] = None
    stem_preview: str
    last_attempt_at: Optional[str] = None


class ItemListResponse(BaseModel):
    items: list[ItemSummaryOut]
    total: int
    page: int
    page_size: int
