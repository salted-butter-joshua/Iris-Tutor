"""STT 编排 —— Voicebox → Whisper HTTP → None(前端 Web Speech 降级)。"""
from __future__ import annotations

import logging
from typing import Optional

from .. import config
from .base import STTProvider, STTUnavailable, TranscriptResult
from .voicebox_stt import VoiceboxSTT
from .whisper_http_stt import WhisperHttpSTT

log = logging.getLogger("tutor.speech.stt")


class STTService:
    def __init__(self, providers: list[STTProvider] | None = None):
        if providers is None:
            providers = self._default_providers()
        self.providers = [p for p in providers if p.available()]

    @staticmethod
    def _default_providers() -> list[STTProvider]:
        order = (config.STT_PROVIDER or "auto").lower()
        voicebox, whisper = VoiceboxSTT(), WhisperHttpSTT()
        if order == "voicebox":
            return [voicebox]
        if order == "whisper":
            return [whisper]
        if order == "none":
            return []
        return [voicebox, whisper]

    def has_server_provider(self) -> bool:
        return bool(self.providers)

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/webm", language: str = "en",
    ) -> Optional[TranscriptResult]:
        if not audio:
            return None
        for provider in self.providers:
            try:
                return provider.transcribe(audio, mime=mime, language=language)
            except STTUnavailable as e:
                log.warning("STT %s 不可用: %s", provider.name, e)
            except Exception:
                log.exception("STT %s 异常", provider.name)
        return None
