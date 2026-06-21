"""TTS(文字转语音)—— 听力音频合成。三层降级 + 缓存 + 对象存储。"""
from .service import TTSService, AudioRef

__all__ = ["TTSService", "AudioRef"]
