"""Discover 排名与候选 API。"""
from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ...discovery import (
    get_candidate_detail,
    get_ranking_page,
    list_available_weeks,
    refresh_weekly_rankings,
    submit_discover_to_store,
    vote_discover_candidate,
)
from ..deps import get_current_user, get_store

router = APIRouter(prefix="/api/discover", tags=["discover"])


class VoteBody(BaseModel):
    vote: int = Field(..., ge=-1, le=1)


class SubmitBody(BaseModel):
    concept_code: str = Field(..., min_length=1, max_length=64)
    skill: str = Field("grammar", max_length=32)
    difficulty: float = Field(0.45, ge=0, le=1)


@router.get("/weeks")
def discover_weeks(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    return {"weeks": list_available_weeks(store)}


@router.post("/refresh")
def discover_refresh(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    return refresh_weekly_rankings(store)


@router.get("/feed")
def discover_feed(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    week: Optional[str] = Query(None),
    skill: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None, pattern="^(beginner|intermediate|advanced|all)$"),
    stage: str = Query("published", pattern="^(draft|published|all)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    refresh: bool = Query(False),
):
    return get_ranking_page(
        store,
        user["id"],
        week_key=week,
        skill=skill,
        difficulty=difficulty,
        stage=stage,
        page=page,
        page_size=page_size,
        refresh=refresh,
    )


@router.post("/submit")
def submit(
    body: SubmitBody,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    candidate_id, err = submit_discover_to_store(
        store,
        user_id=user["id"],
        concept_code=body.concept_code,
        skill=body.skill,
        difficulty=body.difficulty,
    )
    if err:
        raise HTTPException(400, detail=err)
    return {"candidate_id": candidate_id, "ok": True}


@router.get("/{candidate_id}")
def discover_detail(
    candidate_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    detail = get_candidate_detail(store, user["id"], candidate_id)
    if not detail:
        raise HTTPException(404, "候选不存在")
    return detail


@router.post("/{candidate_id}/vote")
def vote(
    candidate_id: str,
    body: VoteBody,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    ok, reason = vote_discover_candidate(store, user["id"], candidate_id, body.vote)
    if not ok:
        raise HTTPException(400, detail=reason or "投票失败")
    return {"ok": True}
