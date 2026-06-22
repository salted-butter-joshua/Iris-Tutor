"""发音评分编排 + 结果缓存。"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Optional

from .. import config
from .base import PronunciationProvider, PronunciationResult, WordScore
from .echoic_pronunciation import EchoicPronunciation
from .heuristic_pronunciation import HeuristicPronunciation

log = logging.getLogger("tutor.speech.pronunciation")


class PronunciationService:
    def __init__(self, provider: PronunciationProvider | None = None, store=None):
        if provider is None:
            provider = self._default_provider()
        self.provider = provider
        self._store = store

    @staticmethod
    def _default_provider() -> PronunciationProvider:
        order = (config.PRONUNCIATION_PROVIDER or "auto").lower()
        echoic = EchoicPronunciation()
        heuristic = HeuristicPronunciation()
        if order == "echoic":
            return echoic
        if order == "heuristic":
            return heuristic
        return echoic if config.ECHOIC_URL else heuristic

    def _cache_key(self, audio: bytes, reference: str) -> str:
        h = hashlib.sha256(audio + reference.encode("utf-8")).hexdigest()
        return f"pron/{h}"

    def score(
        self, audio: bytes, *, reference: str, mime: str = "audio/webm", language: str = "en",
        store=None,
    ) -> Optional[PronunciationResult]:
        st = store or self._store
        key = self._cache_key(audio, reference)
        if st and hasattr(st, "get_speech_cache"):
            cached = st.get_speech_cache(key)
            if cached:
                words = [WordScore(**w) for w in cached.get("words", [])]
                return PronunciationResult(
                    overall=float(cached["overall"]),
                    words=words,
                    transcript=cached.get("transcript", ""),
                    provider=cached.get("provider", ""),
                    reference=cached.get("reference", ""),
                )
        if not self.provider.available():
            log.warning("无可用发音评分 provider")
            return None
        try:
            result = self.provider.score(audio, reference=reference, mime=mime, language=language)
        except Exception:
            log.exception("发音评分失败")
            return None
        if st and hasattr(st, "save_speech_cache"):
            st.save_speech_cache(key, {
                "overall": result.overall,
                "words": [w.__dict__ for w in result.words],
                "transcript": result.transcript,
                "provider": result.provider,
                "reference": result.reference,
            })
        return result
