#!/usr/bin/env python3
"""
可选 Whisper STT 微服务 —— 与 Kokoro TTS 对称。
启动: pip install fastapi uvicorn faster-whisper python-multipart
      python scripts/whisper_server.py
环境: WHISPER_MODEL=base WHISPER_PORT=8600
"""
from __future__ import annotations

import os
import tempfile

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="Iris Whisper STT", version="1.0.0")
_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        name = os.environ.get("WHISPER_MODEL", "base")
        _model = WhisperModel(name, device="cpu", compute_type="int8")
    return _model


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = Form("en"),
):
    data = await file.read()
    if not data:
        return JSONResponse({"detail": "empty audio"}, status_code=400)
    suffix = ".webm" if "webm" in (file.content_type or "") else ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        model = _get_model()
        segments, _info = model.transcribe(path, language=language or None)
        text = " ".join(s.text.strip() for s in segments).strip()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    return {"text": text, "language": language}


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("WHISPER_PORT", "8600"))
    uvicorn.run(app, host="0.0.0.0", port=port)
