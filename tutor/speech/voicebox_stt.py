"""
Voicebox STT —— 可选对接本地 Voicebox (Whisper) REST API。
参考: https://github.com/jamiepine/voicebox  /transcribe
需用户自行运行 Voicebox,设置 TUTOR_VOICEBOX_URL=http://127.0.0.1:17493
"""
from __future__ import annotations

import logging

import httpx

from .. import config
from .base import STTProvider, STTUnavailable, TranscriptResult

log = logging.getLogger("tutor.speech.voicebox")


class VoiceboxSTT(STTProvider):
    name = "voicebox"

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or config.VOICEBOX_URL or "").rstrip("/")

    def available(self) -> bool:
        return bool(self.base_url)

    def transcribe(self, audio: bytes, *, mime: str = "audio/webm", language: str = "en") -> TranscriptResult:
        if not self.base_url:
            raise STTUnavailable("Voicebox URL 未配置")
        ext = "webm" if "webm" in mime else "wav"
        url = f"{self.base_url}/transcribe"
        try:
            with httpx.Client(timeout=120.0) as client:
                res = client.post(
                    url,
                    files={"file": (f"audio.{ext}", audio, mime)},
                    data={"language": language},
                )
                res.raise_for_status()
                data = res.json()
        except Exception as e:
            log.warning("Voicebox transcribe 失败: %s", e)
            raise STTUnavailable(str(e)) from e
        text = (data.get("text") or data.get("transcript") or "").strip()
        if not text:
            raise STTUnavailable("Voicebox 返回空转写")
        return TranscriptResult(text=text, provider=self.name, language=language)
