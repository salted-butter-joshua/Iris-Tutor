from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query

from ..deps import get_current_user, get_store
from ..schemas import ItemListResponse, ItemSummaryOut

router = APIRouter(prefix="/api/items", tags=["items"])


def _stem_preview(payload: dict) -> str:
    stem = payload.get("stem", "")
    passage = payload.get("passage", "")
    text = stem or passage
    return text[:120] + ("…" if len(text) > 120 else "")


@router.get("", response_model=ItemListResponse)
def list_items(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    skill: Optional[str] = Query(None),
    concept_code: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    rows, total = store.list_items(
        user["id"],
        skill=skill,
        concept_code=concept_code,
        q=q,
        page=page,
        page_size=page_size,
    )
    items = []
    for row in rows:
        payload = row.get("payload") or {}
        last_at = row.get("last_attempt_at")
        items.append(ItemSummaryOut(
            id=row["id"],
            skill=row["skill"],
            difficulty=float(row.get("difficulty", 0.5)),
            concept_code=row.get("concept_code"),
            stem_preview=_stem_preview(payload),
            last_attempt_at=last_at.isoformat() if hasattr(last_at, "isoformat") else str(last_at) if last_at else None,
        ))
    return ItemListResponse(items=items, total=total, page=page, page_size=page_size)
