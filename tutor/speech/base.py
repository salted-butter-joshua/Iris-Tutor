"""语音输入/发音评分 —— Provider 接缝(对齐 tutor/tts 设计)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Protocol, runtime_checkable


class STTUnavailable(Exception):
    pass


class PronunciationUnavailable(Exception):
    pass


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    provider: str
    language: str = "en"
    confidence: Optional[float] = None


@dataclass
class WordScore:
    word: str
    score: float  # 0–100
    issue: str = ""  # ok | mispronounced | missing | extra


@dataclass
class PronunciationResult:
    overall: float
    words: list[WordScore] = field(default_factory=list)
    transcript: str = ""
    provider: str = "heuristic"
    reference: str = ""


@runtime_checkable
class STTProvider(Protocol):
    name: str

    def available(self) -> bool: ...
    def transcribe(self, audio: bytes, *, mime: str = "audio/webm", language: str = "en") -> TranscriptResult: ...


@runtime_checkable
class PronunciationProvider(Protocol):
    name: str

    def available(self) -> bool: ...
    def score(
        self, audio: bytes, *, reference: str, mime: str = "audio/webm", language: str = "en",
    ) -> PronunciationResult: ...
