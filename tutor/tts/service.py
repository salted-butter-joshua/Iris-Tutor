"""
TTSService —— 编排三层降级 + 缓存。
  1. MiniMax T2A(云,主)
  2. 本地 Kokoro 微服务(RTX 2080)
  3. 前端 Web Speech(返回 None,由前端用 transcript 朗读兜底)
所有结果按 hash(text+voice+speed+model) 存对象存储,生成过的不重算。

synthesize() 永不抛错:任何环节失败都返回 None,保证出题流程不被 TTS 拖垮。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional

from .. import config
from .base import TTSUnavailable
from .kokoro_tts import KokoroTTS
from .minimax_tts import MiniMaxTTS
from .storage import build_storage


@dataclass(frozen=True)
class AudioRef:
    url: str
    voice: str
    speed: float
    duration_ms: Optional[int] = None

    def as_payload(self) -> dict:
        d = {"url": self.url, "voice": self.voice, "speed": self.speed}
        if self.duration_ms is not None:
            d["duration_ms"] = self.duration_ms
        return d


class TTSService:
    def __init__(self, providers=None, storage="__default__", voice=None):
        if providers is None:
            providers = self._default_providers()
        self.providers = [p for p in providers if p.available()]
        self.storage = build_storage() if storage == "__default__" else storage
        self.voice = voice or config.TTS_VOICE

    @staticmethod
    def _default_providers() -> list:
        order = (config.TTS_PROVIDER or "auto").lower()
        minimax, kokoro = MiniMaxTTS(), KokoroTTS()
        if order == "minimax":
            return [minimax]
        if order == "kokoro":
            return [kokoro]
        if order == "none":
            return []
        return [minimax, kokoro]  # auto:云优先,本地降级

    def enabled(self) -> bool:
        """有可用 provider 且有落地存储,才能产出 audio.url。"""
        return bool(self.providers and self.storage)

    def _key(self, text: str, voice: str, speed: float) -> str:
        raw = f"{voice}|{speed}|{text}".encode("utf-8")
        return f"tts/{hashlib.sha256(raw).hexdigest()}.mp3"

    def synthesize(self, text: str, *, voice=None, speed: float = 1.0) -> Optional[AudioRef]:
        """合成并落地,返回 AudioRef;不可用/失败返回 None(→ 前端 Web Speech)。"""
        if not text or not self.enabled():
            return None
        voice = voice or self.voice
        key = self._key(text, voice, speed)
        try:
            cached = self.storage.url_if_exists(key)
            if cached:
                return AudioRef(url=cached, voice=voice, speed=speed)
            for provider in self.providers:
                try:
                    out = provider.synthesize(text, voice=voice, speed=speed)
                except TTSUnavailable:
                    continue  # 降级到下一个 provider
                except Exception:
                    continue
                url = self.storage.put(key, out.audio, mime=out.mime)
                return AudioRef(url=url, voice=voice, speed=speed)
        except Exception:
            return None
        return None  # 所有 provider 都不可用
