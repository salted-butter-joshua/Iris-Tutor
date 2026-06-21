"""
Kokoro 本地 TTS 微服务 —— 听力降级方案。

契约:
  POST /tts   body={"text": str, "voice": str, "speed": float}  ->  audio/mpeg(mp3 字节)
  GET  /health -> {"status":"ok", "ready": bool}

Docker 镜像:依赖预装 spaCy;Kokoro-82M 权重在首次启动时经 HF_ENDPOINT 下载并缓存到 volume。
"""
from __future__ import annotations

import io
import os
import re
import subprocess
from contextlib import asynccontextmanager

import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

SAMPLE_RATE = 24000
DEFAULT_VOICE = os.environ.get("KOKORO_VOICE", "af_heart")
LANG_CODE = os.environ.get("KOKORO_LANG", "a")
_KOKORO_VOICE_RE = re.compile(r"^[a-z]{2}_[a-z][a-z0-9_]*$")

_pipeline = None
_ready = False


def _resolve_voice(voice: str | None) -> str:
    if voice and _KOKORO_VOICE_RE.match(voice):
        return voice
    return DEFAULT_VOICE


def _get_pipeline():
    global _pipeline
    if _pipeline is None:
        from kokoro import KPipeline  # type: ignore
        _pipeline = KPipeline(lang_code=LANG_CODE)
    return _pipeline


def _warmup_pipeline() -> None:
    pipeline = _get_pipeline()
    chunks = [audio for _, _, audio in pipeline("Hello.", voice=DEFAULT_VOICE, speed=1.0)]
    if not chunks:
        raise RuntimeError("Kokoro 预热未产出音频")


def _audio_to_mp3(audio, sample_rate: int = SAMPLE_RATE) -> bytes:
    """优先 lameenc(Docker 内无 ffmpeg);本地开发可回退 ffmpeg。
    Kokoro 管道返回 torch.Tensor;统一转 numpy 再编码。"""
    if hasattr(audio, "detach"):  # torch.Tensor
        audio = audio.detach().cpu().numpy()
    audio = np.asarray(audio, dtype=np.float32)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16)
    try:
        import lameenc  # type: ignore

        enc = lameenc.Encoder()
        enc.set_in_sample_rate(sample_rate)
        enc.set_channels(1)
        enc.set_bit_rate(128)
        # lameenc 返回 bytearray;FastAPI Response 期望 bytes,显式转一下。
        return bytes(enc.encode(pcm.tobytes()) + enc.flush())
    except ImportError:
        buf = io.BytesIO()
        sf.write(buf, audio, sample_rate, format="WAV")
        proc = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
             "-f", "mp3", "-b:a", "128k", "pipe:1"],
            input=buf.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg 失败: {proc.stderr.decode(errors='ignore')[:200]}")
        return proc.stdout


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _ready
    import asyncio

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _warmup_pipeline)
    _ready = True
    yield


app = FastAPI(title="Kokoro TTS (local fallback)", lifespan=lifespan)


class TTSRequest(BaseModel):
    text: str
    voice: str | None = None
    speed: float = 1.0


@app.get("/health")
def health():
    return {"status": "ok", "ready": _ready, "model": "kokoro-82M", "voice": DEFAULT_VOICE}


@app.post("/tts")
def tts(req: TTSRequest):
    if not req.text.strip():
        raise HTTPException(400, "text 不能为空")
    if not _ready:
        raise HTTPException(503, "Kokoro 正在预热,请稍后重试")
    try:
        pipeline = _get_pipeline()
        voice = _resolve_voice(req.voice)
        chunks = [audio for _, _, audio in pipeline(req.text, voice=voice, speed=req.speed)]
        if not chunks:
            raise HTTPException(500, "Kokoro 未产出音频")
        # Kokoro 管道返回 torch.Tensor;统一转 numpy 再拼接,避免 np.concatenate
        # 在多 chunk 路径上对 tensor 行为不稳。
        numpy_chunks = []
        for c in chunks:
            if hasattr(c, "detach"):
                c = c.detach().cpu().numpy()
            numpy_chunks.append(np.asarray(c, dtype=np.float32))
        audio = numpy_chunks[0] if len(numpy_chunks) == 1 else np.concatenate(numpy_chunks)
        mp3 = _audio_to_mp3(audio)
        return Response(content=mp3, media_type="audio/mpeg")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"合成失败: {e}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("KOKORO_PORT", "8500")))
