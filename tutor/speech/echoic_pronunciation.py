"""
Echoic 发音评分 —— 可选对接自托管 Echoic 后端。
https://github.com/xialeistudio/echoic
配置 TUTOR_ECHOIC_URL 后优先使用;失败则降级启发式。
"""
from __future__ import annotations

import logging

import httpx

from .. import config
from .base import (
    PronunciationProvider, PronunciationResult, PronunciationUnavailable, WordScore,
)
from .heuristic_pronunciation import HeuristicPronunciation

log = logging.getLogger("tutor.speech.echoic")


class EchoicPronunciation(PronunciationProvider):
    name = "echoic"

    def __init__(self, base_url: str | None = None, fallback: PronunciationProvider | None = None):
        self.base_url = (base_url or config.ECHOIC_URL or "").rstrip("/")
        self.fallback = fallback or HeuristicPronunciation()

    def available(self) -> bool:
        return bool(self.base_url) or self.fallback.available()

    def score(
        self, audio: bytes, *, reference: str, mime: str = "audio/webm", language: str = "en",
    ) -> PronunciationResult:
        if not self.base_url:
            return self.fallback.score(audio, reference=reference, mime=mime, language=language)
        url = f"{self.base_url}/api/v1/practice/score"
        ext = "webm" if "webm" in mime else "wav"
        try:
            with httpx.Client(timeout=180.0) as client:
                res = client.post(
                    url,
                    files={"audio": (f"rec.{ext}", audio, mime)},
                    data={"reference_text": reference, "language": language},
                )
                if res.status_code >= 400:
                    raise PronunciationUnavailable(res.text[:200])
                data = res.json()
        except Exception as e:
            log.warning("Echoic 评分失败,降级启发式: %s", e)
            return self.fallback.score(audio, reference=reference, mime=mime, language=language)

        words = []
        for w in data.get("words", data.get("word_scores", [])):
            words.append(WordScore(
                word=str(w.get("word", "")),
                score=float(w.get("score", w.get("accuracy", 0))),
                issue=str(w.get("issue", w.get("status", "ok"))),
            ))
        overall = float(data.get("overall", data.get("accuracy_score", 0)))
        if overall <= 1:
            overall *= 100
        return PronunciationResult(
            overall=round(overall, 1),
            words=words or self.fallback.score(audio, reference=reference, mime=mime).words,
            transcript=str(data.get("transcript", "")),
            provider=self.name,
            reference=reference,
        )
