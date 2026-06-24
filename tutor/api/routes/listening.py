"""听力语料库 API —— 目录、管理、音频上传。"""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Annotated, Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ... import config
from ...listening.repository import CorpusRepository
from ..deps import get_current_user, get_store
from ..schemas import ListeningCorpusOut

router = APIRouter(prefix="/api/listening", tags=["listening"])

_SAFE_ID = re.compile(r"^[a-zA-Z0-9_-]{2,64}$")


class CorpusQuestionIn(BaseModel):
    stem: str = Field(min_length=1)
    options: list[str] = Field(min_length=2, max_length=6)
    answer: int = Field(ge=0, le=5)
    explanation_zh: str = ""
    concept_code: str = "listening.detail"


class SubtitleCueIn(BaseModel):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    text: str = Field(min_length=1)


class CorpusCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    transcript: str = Field(min_length=1, max_length=8000)
    source: str = Field(default="custom", max_length=32)
    source_label: str = Field(default="我的语料", max_length=80)
    difficulty: float = Field(default=0.5, ge=0, le=1)
    external_url: Optional[str] = None
    audio_url: Optional[str] = None
    subtitle_cues: list[SubtitleCueIn] = Field(default_factory=list)
    questions: list[CorpusQuestionIn] = Field(default_factory=list)


def _repo(store=Depends(get_store)) -> CorpusRepository:
    return CorpusRepository(store)


@router.get("/corpus", response_model=list[ListeningCorpusOut])
def corpus_catalog(
    user: Annotated[dict, Depends(get_current_user)],
    repo: CorpusRepository = Depends(_repo),
):
    return [ListeningCorpusOut(**row) for row in repo.list_catalog(user_id=user["id"])]


@router.get("/corpus/{corpus_id}", response_model=ListeningCorpusOut)
def corpus_detail(
    corpus_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    repo: CorpusRepository = Depends(_repo),
):
    row = next((r for r in repo.list_catalog(user_id=user["id"]) if r["id"] == corpus_id), None)
    if not row:
        raise HTTPException(404, "语料不存在")
    return ListeningCorpusOut(**row)


@router.post("/corpus", response_model=ListeningCorpusOut)
def corpus_create(
    body: CorpusCreateRequest,
    user: Annotated[dict, Depends(get_current_user)],
    repo: CorpusRepository = Depends(_repo),
):
    data: dict[str, Any] = body.model_dump()
    cid = repo.save_user_corpus(user["id"], data)
    row = next((r for r in repo.list_catalog(user_id=user["id"]) if r["id"] == cid), None)
    if not row:
        raise HTTPException(500, "保存失败")
    return ListeningCorpusOut(**row)


@router.delete("/corpus/{corpus_id}")
def corpus_delete(
    corpus_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    repo: CorpusRepository = Depends(_repo),
):
    if not _SAFE_ID.match(corpus_id):
        raise HTTPException(400, "无效 ID")
    passage = repo.get(corpus_id, user_id=user["id"])
    if not passage or passage.is_builtin:
        raise HTTPException(404, "无法删除内置或他人语料")
    if not repo.delete_user_corpus(user["id"], corpus_id):
        raise HTTPException(404, "语料不存在")
    return {"ok": True}


@router.post("/corpus/{corpus_id}/audio")
async def corpus_upload_audio(
    corpus_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    repo: CorpusRepository = Depends(_repo),
    file: UploadFile = File(...),
):
    if not _SAFE_ID.match(corpus_id):
        raise HTTPException(400, "无效 ID")
    passage = repo.get(corpus_id, user_id=user["id"])
    if not passage or passage.is_builtin:
        raise HTTPException(404, "仅可为自己的语料上传音频")
    if not config.AUDIO_DIR:
        raise HTTPException(503, "未配置 TUTOR_AUDIO_DIR，无法上传音频")
    content_type = (file.content_type or "").lower()
    if "audio" not in content_type and not (file.filename or "").lower().endswith((".mp3", ".m4a", ".wav", ".ogg")):
        raise HTTPException(400, "请上传音频文件 (mp3/m4a/wav)")
    ext = Path(file.filename or "audio.mp3").suffix.lower() or ".mp3"
    dest_dir = Path(config.AUDIO_DIR) / "corpus"
    dest_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{corpus_id}-{uuid.uuid4().hex[:8]}{ext}"
    dest = dest_dir / fname
    data = await file.read()
    if not data or len(data) > 25 * 1024 * 1024:
        raise HTTPException(400, "音频为空或超过 25MB")
    dest.write_bytes(data)
    audio_url = f"/media/corpus/{fname}"
    if not repo.update_audio_url(user["id"], corpus_id, audio_url):
        raise HTTPException(404, "更新失败")
    return {"ok": True, "audio_url": audio_url}
