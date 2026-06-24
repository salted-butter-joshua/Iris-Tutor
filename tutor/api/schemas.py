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
    # 听力：single=一段一题, set=一段多题, dictation=听写, passive=纯听
    listening_mode: Optional[str] = Field(default=None, pattern="^(single|set|dictation|passive)$")
    listening_source: Optional[str] = Field(default=None, pattern="^(ai|corpus)$")
    corpus_id: Optional[str] = None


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
    # 听力套题元数据
    passage_id: Optional[str] = None
    set_index: Optional[int] = None
    set_size: Optional[int] = None
    source: Optional[str] = None
    source_title: Optional[str] = None
    source_label: Optional[str] = None
    listening_mode: Optional[str] = None
    item_type: Optional[str] = None
    external_url: Optional[str] = None
    subtitle_cues: Optional[list[dict[str, Any]]] = None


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


class KeyWordOut(BaseModel):
    word: str
    pos: str = ""
    definition: str = ""
    example: str = ""


class GradeOut(BaseModel):
    is_correct: Optional[bool]
    score: Optional[float] = None
    comment_zh: str = ""
    errors: list[ErrorOut] = Field(default_factory=list)
    correct_index: Optional[int] = None
    transcript: Optional[str] = None
    key_words: list[KeyWordOut] = Field(default_factory=list)
    dictation_score: Optional[float] = None


class PracticeAnswerResponse(BaseModel):
    result: GradeOut
    done: bool
    next_question: Optional[QuestionOut] = None
    stats: Optional[dict[str, Any]] = None


class ListeningCorpusOut(BaseModel):
    id: str
    title: str
    source: str
    source_label: str
    difficulty: float
    question_count: int
    excerpt: str
    audio_url: Optional[str] = None
    external_url: Optional[str] = None
    has_subtitles: bool = False
    is_builtin: bool = False
    owner_id: Optional[str] = None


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
    writing_answered: int = 0
    writing_avg_score: float = 0.0
    vocab_due: int = 0
    wordbook_count: int = 0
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


class WordLookupOut(BaseModel):
    word: str
    phonetic: str = ""
    pos: str = ""
    definition: str = ""
    example: str = ""
    audio_url: Optional[str] = None


class VocabAddRequest(BaseModel):
    word: str = Field(min_length=1, max_length=64)
    source: Optional[str] = None
    context: Optional[str] = None


class VocabWordbookItemOut(BaseModel):
    id: str
    word: str
    definition: str = ""
    pos: str = ""
    phonetic: str = ""
    source: Optional[str] = None
    context: Optional[str] = None
    box: int = 1
    created_at: str


class VocabSummaryOut(BaseModel):
    total: int
    due: int


class WordbookPageOut(BaseModel):
    items: list[VocabWordbookItemOut]
    total: int
    has_more: bool
    limit: int
    offset: int


class VocabReviewItemOut(BaseModel):
    id: str
    word: str
    definition: str = ""
    pos: str = ""
    phonetic: str = ""
    example: str = ""
    box: int = 1


class VocabReviewPageOut(BaseModel):
    items: list[VocabReviewItemOut]
    total_due: int
    has_more: bool
    limit: int


class VocabReviewSubmitRequest(BaseModel):
    remembered: bool


class WritingAttemptOut(BaseModel):
    id: str
    item_id: str
    prompt: str
    guidance: Optional[str] = None
    answer: str
    score: Optional[float] = None
    comment_zh: str = ""
    key_words: list[KeyWordOut] = Field(default_factory=list)
    created_at: str


class WritingHistoryResponse(BaseModel):
    items: list[WritingAttemptOut]
    total: int
    page: int
    page_size: int


class TranscriptOut(BaseModel):
    text: str
    provider: str
    language: str = "en"


class WordScoreOut(BaseModel):
    word: str
    score: float
    issue: str = "ok"


class PronunciationOut(BaseModel):
    overall: float
    transcript: str = ""
    reference: str = ""
    provider: str = ""
    words: list[WordScoreOut] = Field(default_factory=list)


class SpeechCapabilitiesOut(BaseModel):
    stt_server: bool = False
    pronunciation_server: bool = False
    tts_server: bool = False


class SpeakOut(BaseModel):
    url: str
    voice: str = ""
    speed: float = 1.0


class TranslateOut(BaseModel):
    translation: str
    source: str
