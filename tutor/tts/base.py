"""
TTS 接缝 —— provider 与 storage 的抽象。
和 llm.py 一个思路:把"谁来合成、存哪里"藏在抽象后面,降级/换实现不影响上层。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol, runtime_checkable


class TTSUnavailable(Exception):
    """provider 暂不可用(未配置 / 网络失败 / 服务挂了)。触发降级到下一层。"""


@dataclass(frozen=True)
class Synthesized:
    audio: bytes          # 合成出的音频字节
    mime: str = "audio/mpeg"
    ext: str = "mp3"


@runtime_checkable
class TTSProvider(Protocol):
    name: str

    def available(self) -> bool: ...
    def synthesize(self, text: str, *, voice: str, speed: float) -> Synthesized: ...


@runtime_checkable
class AudioStorage(Protocol):
    """把音频字节落地并返回可被前端访问的 URL。"""

    def url_if_exists(self, key: str) -> Optional[str]: ...
    def put(self, key: str, data: bytes, *, mime: str) -> str: ...
