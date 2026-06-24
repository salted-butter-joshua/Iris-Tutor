"""FastAPI 应用入口。"""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import auth, chat, discovery, items, listening, practice, review, speech, stats, vocabulary, writing

app = FastAPI(
    title="Iris English Tutor API",
    version="1.0.0",
    description="Iris 英语老师 V1 — 练习 / 复习 / 对话 / 统计",
)

_origins = os.environ.get(
    "TUTOR_CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(practice.router)
app.include_router(listening.router)
app.include_router(review.router)
app.include_router(chat.router)
app.include_router(stats.router)
app.include_router(items.router)
app.include_router(discovery.router)
app.include_router(vocabulary.router)
app.include_router(writing.router)
app.include_router(speech.router)

# 本地音频兜底:配置了 TUTOR_AUDIO_DIR 时,把目录挂到 /media 供前端访问。
from .. import config as _config  # noqa: E402

if _config.AUDIO_DIR:
    import os as _os

    from fastapi.staticfiles import StaticFiles  # noqa: E402

    _os.makedirs(_config.AUDIO_DIR, exist_ok=True)
    app.mount("/media", StaticFiles(directory=_config.AUDIO_DIR), name="media")


@app.get("/api/health")
def health():
    from ..store_factory import store_backend

    return {"status": "ok", "version": "1.0.0", "db": store_backend()}
