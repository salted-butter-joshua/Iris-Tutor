"""写作档案 API。"""
from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from ..deps import get_current_user, get_store
from ..schemas import WritingAttemptOut, WritingHistoryResponse

router = APIRouter(prefix="/api/writing", tags=["writing"])


def _answer_text(answer) -> str:
    if answer is None:
        return ""
    if isinstance(answer, str):
        try:
            parsed = json.loads(answer)
            return parsed if isinstance(parsed, str) else str(parsed)
        except json.JSONDecodeError:
            return answer
    return str(answer)


def _feedback_dict(row: dict) -> dict:
    fb = row.get("feedback")
    if not fb:
        return {}
    if isinstance(fb, str):
        try:
            return json.loads(fb)
        except json.JSONDecodeError:
            return {}
    return fb


@router.get("/history", response_model=WritingHistoryResponse)
def writing_history(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    rows, total = store.list_writing_attempts(user["id"], page=page, page_size=page_size)
    items = []
    for row in rows:
        payload = row.get("item_payload") or {}
        fb = _feedback_dict(row)
        created = row.get("created_at")
        items.append(WritingAttemptOut(
            id=row["id"],
            item_id=row.get("item_id") or "",
            prompt=payload.get("stem", ""),
            guidance=payload.get("guidance"),
            answer=_answer_text(row.get("answer")),
            score=row.get("score"),
            comment_zh=fb.get("comment_zh", ""),
            key_words=fb.get("key_words", []),
            created_at=created.isoformat() if hasattr(created, "isoformat") else str(created),
        ))
    return WritingHistoryResponse(items=items, total=total, page=page, page_size=page_size)
