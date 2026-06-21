"""
KokoroTTS —— 本地降级 TTS 客户端。
指向独立运行的 Kokoro 微服务(RTX 2080 上跑,见 scripts/kokoro_server.py)。
微服务契约:POST {url}  body={"text","voice","speed"}  ->  audio/mpeg 字节。

云端 MiniMax 不可用时由 TTSService 调到这里;此处再不可用则降级前端 Web Speech。
"""
from __future__ import annotations

from .. import config
from .base import Synthesized, TTSUnavailable


class KokoroTTS:
    name = "kokoro"

    def __init__(self, url=None):
        self.url = (url or config.KOKORO_URL or "").rstrip("/")

    def available(self) -> bool:
        return bool(self.url)

    def synthesize(self, text: str, *, voice: str, speed: float) -> Synthesized:
        if not self.available():
            raise TTSUnavailable("Kokoro 微服务地址未配置(TUTOR_KOKORO_URL)")
        try:
            import httpx
        except ImportError as e:  # pragma: no cover
            raise TTSUnavailable(f"缺少 httpx: {e}")
        try:
            resp = httpx.post(
                self.url,
                json={"text": text, "voice": voice, "speed": speed},
                timeout=120.0,  # 首次加载模型较慢;镜像预热后通常数秒内返回
            )
            resp.raise_for_status()
        except Exception as e:
            raise TTSUnavailable(f"Kokoro 微服务请求失败: {e}")
        audio = resp.content
        if not audio:
            raise TTSUnavailable("Kokoro 微服务返回空音频")
        return Synthesized(audio=audio, mime="audio/mpeg", ext="mp3")
