"""词汇 API —— 查词、生词本、SRS 复习。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from ...vocab.service import lookup_word, normalize_word
from ..deps import get_current_user, get_scheduler, get_store
from ..schemas import (
    VocabAddRequest,
    VocabReviewItemOut,
    VocabReviewSubmitRequest,
    VocabWordbookItemOut,
    WordLookupOut,
)

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


@router.get("/lookup", response_model=WordLookupOut)
def vocab_lookup(
    word: str = Query(..., min_length=1, max_length=64),
    user: Annotated[dict, Depends(get_current_user)] = None,
    store=Depends(get_store),
):
    w = normalize_word(word)
    if not w:
        raise HTTPException(400, "无效单词")
    result = lookup_word(store, w)
    if not result:
        raise HTTPException(404, f"未找到「{w}」的释义")
    return WordLookupOut(**result.model_dump())


@router.get("/wordbook", response_model=list[VocabWordbookItemOut])
def wordbook(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    rows = store.list_user_words(user["id"])
    out = []
    for row in rows:
        defn = row.get("definition") or {}
        if isinstance(defn, str):
            import json
            defn = json.loads(defn)
        out.append(VocabWordbookItemOut(
            id=row["id"],
            word=row["word"],
            definition=defn.get("definition", ""),
            pos=defn.get("pos", ""),
            phonetic=defn.get("phonetic", ""),
            source=row.get("source"),
            context=row.get("context"),
            box=row.get("box", 1),
            created_at=row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        ))
    return out


@router.post("/wordbook", response_model=VocabWordbookItemOut)
def add_to_wordbook(
    body: VocabAddRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    scheduler=Depends(get_scheduler),
):
    w = normalize_word(body.word)
    if not w:
        raise HTTPException(400, "无效单词")
    definition = lookup_word(store, w)
    if not definition:
        raise HTTPException(404, f"未找到「{w}」的释义")
    box, nxt = scheduler.first_schedule()
    wid = store.add_user_word(user["id"], {
        "word": w,
        "definition": definition.model_dump(),
        "source": body.source,
        "context": body.context,
        "box": box,
        "next_review": nxt.isoformat(),
    })
    return VocabWordbookItemOut(
        id=wid,
        word=w,
        definition=definition.definition,
        pos=definition.pos,
        phonetic=definition.phonetic,
        source=body.source,
        context=body.context,
        box=box,
        created_at=datetime.now(timezone.utc).isoformat(),
    )


@router.delete("/wordbook/{word_id}")
def remove_from_wordbook(
    word_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    if not store.delete_user_word(user["id"], word_id):
        raise HTTPException(404, "生词不存在")
    return {"ok": True}


@router.get("/due", response_model=list[VocabReviewItemOut])
def due_vocab(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    limit: int = Query(20, ge=1, le=50),
):
    rows = store.due_user_words(user["id"], datetime.now(timezone.utc), limit)
    out = []
    for row in rows:
        defn = row.get("definition") or {}
        if isinstance(defn, str):
            import json
            defn = json.loads(defn)
        out.append(VocabReviewItemOut(
            id=row["id"],
            word=row["word"],
            definition=defn.get("definition", ""),
            pos=defn.get("pos", ""),
            phonetic=defn.get("phonetic", ""),
            example=defn.get("example", ""),
            box=row.get("box", 1),
        ))
    return out


@router.post("/{word_id}/review")
def review_vocab(
    word_id: str,
    body: VocabReviewSubmitRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    scheduler=Depends(get_scheduler),
):
    words = store.list_user_words(user["id"], limit=10000)
    row = next((w for w in words if w["id"] == word_id), None)
    if not row:
        raise HTTPException(404, "生词不存在")
    new_box, nxt = scheduler.on_review(row.get("box", 1), body.remembered)
    store.update_user_word_schedule(word_id, new_box, nxt)
    return {"ok": True, "box": new_box}
