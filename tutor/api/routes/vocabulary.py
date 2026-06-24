"""词汇 API —— 查词、生词本、SRS 复习。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ...vocab.public_decks import get_deck, list_decks
from ...vocab.service import (
    definition_for_import,
    enrich_user_word_definition,
    lookup_word,
    normalize_word,
)
from ..deps import get_current_user, get_scheduler, get_store
from ..schemas import (
    VocabAddRequest,
    VocabReviewItemOut,
    VocabReviewPageOut,
    VocabReviewSubmitRequest,
    VocabSummaryOut,
    VocabWordbookItemOut,
    WordLookupOut,
    WordbookPageOut,
)

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


def _wordbook_item(row: dict) -> VocabWordbookItemOut:
    defn = row.get("definition") or {}
    if isinstance(defn, str):
        import json
        defn = json.loads(defn)
    return VocabWordbookItemOut(
        id=row["id"],
        word=row["word"],
        definition=defn.get("definition", ""),
        pos=defn.get("pos", ""),
        phonetic=defn.get("phonetic", ""),
        source=row.get("source"),
        context=row.get("context"),
        box=row.get("box", 1),
        created_at=row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
    )


@router.get("/summary", response_model=VocabSummaryOut)
def vocab_summary(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    stats = store.vocab_stats(user["id"])
    return VocabSummaryOut(total=stats["total"], due=stats["due"])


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


@router.get("/wordbook", response_model=WordbookPageOut)
def wordbook(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    source: Optional[str] = Query(None, description="按来源筛选，如 public:cet4_core"),
):
    total = store.count_user_words(user["id"], source_prefix=source)
    rows = store.list_user_words(
        user["id"],
        limit=limit,
        offset=offset,
        source_prefix=source,
    )
    items = [_wordbook_item(r) for r in rows]
    return WordbookPageOut(
        items=items,
        total=total,
        has_more=offset + len(items) < total,
        limit=limit,
        offset=offset,
    )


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


@router.get("/decks")
def public_decks(
    user: Annotated[dict, Depends(get_current_user)],
):
    return {"decks": list_decks()}


@router.get("/decks/{deck_id}")
def public_deck_detail(
    deck_id: str,
    user: Annotated[dict, Depends(get_current_user)],
):
    deck = get_deck(deck_id)
    if not deck:
        raise HTTPException(404, "词库不存在")
    return deck


@router.post("/decks/{deck_id}/import")
def import_public_deck(
    deck_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    scheduler=Depends(get_scheduler),
):
    deck = get_deck(deck_id)
    if not deck:
        raise HTTPException(404, "词库不存在")
    words = deck["words"]
    total = len(words)
    box, nxt = scheduler.first_schedule()
    batch: list[dict] = []
    skipped = 0
    for raw in words:
        w = normalize_word(raw)
        if not w:
            skipped += 1
            continue
        defn = definition_for_import(store, w)
        if not defn:
            skipped += 1
            continue
        batch.append({
            "word": w,
            "definition": defn,
            "source": f"public:{deck_id}",
            "context": deck["title"],
            "box": box,
            "next_review": nxt.isoformat(),
        })
    added = 0
    if batch:
        if hasattr(store, "add_user_words_batch"):
            added = store.add_user_words_batch(user["id"], batch)
        else:
            for item in batch:
                store.add_user_word(user["id"], item)
                added += 1
    return {
        "ok": True,
        "deck_id": deck_id,
        "added": added,
        "skipped": skipped,
        "total": total,
        "note": "词写入同一本生词本；重复词会更新来源。复习每次加载一批，标签数字为全库统计。",
    }


@router.get("/due", response_model=VocabReviewPageOut)
def due_vocab(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    limit: int = Query(50, ge=1, le=100),
):
    stats = store.vocab_stats(user["id"])
    rows = store.due_user_words(user["id"], datetime.now(timezone.utc), limit)
    out = []
    enrich_budget = 3
    for row in rows:
        defn = row.get("definition") or {}
        if isinstance(defn, str):
            import json
            defn = json.loads(defn)
        if enrich_budget > 0 and (not defn.get("definition") or defn.get("pending_lookup")):
            defn = enrich_user_word_definition(store, row["id"], row["word"], defn)
            enrich_budget -= 1
        out.append(VocabReviewItemOut(
            id=row["id"],
            word=row["word"],
            definition=defn.get("definition", ""),
            pos=defn.get("pos", ""),
            phonetic=defn.get("phonetic", ""),
            example=defn.get("example", ""),
            box=row.get("box", 1),
        ))
    return VocabReviewPageOut(
        items=out,
        total_due=stats["due"],
        has_more=stats["due"] > len(out),
        limit=limit,
    )


@router.post("/{word_id}/enrich", response_model=VocabReviewItemOut)
def enrich_vocab_word(
    word_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    """复习/生词本：按需拉取释义（缓存 → 多源词典）。"""
    row = store.get_user_word(user["id"], word_id) if hasattr(store, "get_user_word") else None
    if not row:
        words = store.list_user_words(user["id"], limit=10000)
        row = next((w for w in words if w["id"] == word_id), None)
    if not row:
        raise HTTPException(404, "生词不存在")
    defn = row.get("definition") or {}
    if isinstance(defn, str):
        import json
        defn = json.loads(defn)
    defn = enrich_user_word_definition(store, word_id, row["word"], defn)
    return VocabReviewItemOut(
        id=row["id"],
        word=row["word"],
        definition=defn.get("definition", ""),
        pos=defn.get("pos", ""),
        phonetic=defn.get("phonetic", ""),
        example=defn.get("example", ""),
        box=row.get("box", 1),
    )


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
