"""Whisper HTTP 微服务 STT —— 与 Kokoro 对称,可选 docker 部署。"""
from __future__ import annotations

import logging

import httpx

from .. import config
from .base import STTProvider, STTUnavailable, TranscriptResult

log = logging.getLogger("tutor.speech.whisper")


class WhisperHttpSTT(STTProvider):
    name = "whisper_http"

    def __init__(self, url: str | None = None):
        base = url or config.WHISPER_URL or ""
        self.url = base if base.endswith("/transcribe") else f"{base.rstrip('/')}/transcribe"

    def available(self) -> bool:
        return bool(config.WHISPER_URL)

    def transcribe(self, audio: bytes, *, mime: str = "audio/webm", language: str = "en") -> TranscriptResult:
        if not config.WHISPER_URL:
            raise STTUnavailable("Whisper URL 未配置")
        ext = "webm" if "webm" in mime else "wav"
        try:
            with httpx.Client(timeout=120.0) as client:
                res = client.post(
                    self.url,
                    files={"file": (f"audio.{ext}", audio, mime)},
                    data={"language": language},
                )
                res.raise_for_status()
                data = res.json()
        except Exception as e:
            log.warning("Whisper HTTP 失败: %s", e)
            raise STTUnavailable(str(e)) from e
        text = (data.get("text") or "").strip()
        if not text:
            raise STTUnavailable("Whisper 返回空转写")
        return TranscriptResult(text=text, provider=self.name, language=language)
