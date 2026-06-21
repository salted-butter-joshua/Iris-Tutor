"""
MiniMaxTTS —— 云端主力 TTS,调 MiniMax T2A(Text-to-Audio)v2 接口。
失败一律抛 TTSUnavailable,由 TTSService 降级到本地 Kokoro / 前端 Web Speech。

如 MiniMax T2A 字段日后有出入,只改这一个文件(接口不变)。
"""
from __future__ import annotations

from .. import config
from .base import Synthesized, TTSUnavailable


class MiniMaxTTS:
    name = "minimax"

    def __init__(self, api_key=None, base_url=None, group_id=None, model=None):
        self.api_key = api_key or config.API_KEY
        self.base_url = (base_url or config.BASE_URL).rstrip("/")
        self.group_id = group_id or config.MINIMAX_GROUP_ID
        self.model = model or config.MINIMAX_TTS_MODEL

    def available(self) -> bool:
        # T2A 需要 api_key + GroupId,二者缺一不可。
        return bool(self.api_key and self.group_id)

    def synthesize(self, text: str, *, voice: str, speed: float) -> Synthesized:
        if not self.available():
            raise TTSUnavailable("MiniMax TTS 未配置 API_KEY / GroupId")
        try:
            import httpx
        except ImportError as e:  # pragma: no cover
            raise TTSUnavailable(f"缺少 httpx: {e}")

        url = f"{self.base_url}/t2a_v2?GroupId={self.group_id}"
        body = {
            "model": self.model,
            "text": text,
            "stream": False,
            "voice_setting": {"voice_id": voice, "speed": speed, "vol": 1.0, "pitch": 0},
            "audio_setting": {"sample_rate": 24000, "bitrate": 128000,
                              "format": "mp3", "channel": 1},
        }
        try:
            resp = httpx.post(
                url, json=body,
                headers={"Authorization": f"Bearer {self.api_key}",
                         "Content-Type": "application/json"},
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            raise TTSUnavailable(f"MiniMax TTS 请求失败: {e}")

        base_resp = data.get("base_resp") or {}
        if base_resp.get("status_code") not in (0, None):
            raise TTSUnavailable(f"MiniMax TTS 返回错误: {base_resp}")
        audio_hex = (data.get("data") or {}).get("audio")
        if not audio_hex:
            raise TTSUnavailable(f"MiniMax TTS 无音频: {str(data)[:200]}")
        try:
            audio = bytes.fromhex(audio_hex)
        except ValueError as e:
            raise TTSUnavailable(f"MiniMax TTS 音频解码失败: {e}")
        return Synthesized(audio=audio, mime="audio/mpeg", ext="mp3")
