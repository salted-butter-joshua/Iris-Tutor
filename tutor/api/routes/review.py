from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ... import engine
from ..deps import get_current_user, get_scheduler, get_store
from ..schemas import ReviewItemOut, ReviewSubmitRequest

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/due", response_model=list[ReviewItemOut])
def due_reviews(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    rows = engine.get_due_reviews(store, user_id=user["id"])
    return [
        ReviewItemOut(
            id=r["id"],
            skill=r["skill"],
            error_type=r.get("error_type"),
            your_answer=r.get("your_answer"),
            correct_answer=r["correct_answer"],
            explanation_zh=r.get("explanation_zh"),
            box=r["box"],
        )
        for r in rows
    ]


@router.post("/{error_id}")
def submit_review(
    error_id: str,
    body: ReviewSubmitRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    scheduler=Depends(get_scheduler),
):
    errors = store.all_errors(user["id"])
    err = next((e for e in errors if e["id"] == error_id), None)
    if not err:
        from fastapi import HTTPException
        raise HTTPException(404, "错题不存在")
    engine.apply_review(store, scheduler, error_id=error_id, box=err["box"], remembered=body.remembered)
    return {"ok": True}
