"""练习 API —— 多 Skill 支持。"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ...contracts import Skill
from ... import engine
from ..deps import get_ability, get_current_user, get_registry, get_scheduler, get_store
from ..schemas import (
    AnswerRequest,
    GradeOut,
    ErrorOut,
    KeyWordOut,
    PracticeAnswerResponse,
    PracticeStartRequest,
    PracticeStartResponse,
    QuestionOut,
    QuestionPayload,
)
from ...graph.practice_graph import (
    build_practice_graph,
    grade_answer,
    load_session_state,
    persist_session,
)

router = APIRouter(prefix="/api/practice", tags=["practice"])


def _resolve_skill(raw: str, registry) -> Skill:
    try:
        skill = Skill(raw)
    except ValueError:
        raise HTTPException(400, f"未知 skill: {raw}")
    try:
        registry.get(skill)
    except KeyError:
        raise HTTPException(400, f"skill 尚未开放: {raw}")
    return skill


def _question_out(state: dict, index: int) -> QuestionOut:
    payload = state["current_payload"]
    audio = payload.get("audio")
    # 始终下发 transcript,由前端默认隐藏、用户按需「显示原文」。
    transcript = payload.get("transcript")
    return QuestionOut(
        item_id=state["current_item_id"],
        payload=QuestionPayload(
            stem=payload["stem"],
            options=payload["options"],
            passage=payload.get("passage"),
            transcript=transcript,
            audio=audio,
            guidance=payload.get("guidance"),
            min_words=payload.get("min_words"),
        ),
        index=index + 1,
        total=state["n_total"],
        difficulty=state.get("difficulty", 0.5),
        skill=state.get("skill", Skill.grammar.value),
    )


@router.post("/start", response_model=PracticeStartResponse)
def start_practice(
    body: PracticeStartRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    registry=Depends(get_registry),
    scheduler=Depends(get_scheduler),
    ability=Depends(get_ability),
):
    skill = _resolve_skill(body.skill, registry)
    plugin = registry.get(skill)
    graph = build_practice_graph(store, plugin, scheduler, ability)
    session_id = uuid.uuid4().hex
    init: dict = {
        "user_id": user["id"],
        "session_id": session_id,
        "skill": skill.value,
        "n_total": body.n,
        "n_answered": 0,
        "current_index": 0,
        "phase": "generating",
    }
    out = graph.invoke(init)
    if out.get("phase") == "done" and out.get("error"):
        raise HTTPException(500, out["error"])
    persist_session(store, user["id"], session_id, out)
    return PracticeStartResponse(
        session_id=session_id,
        question=_question_out(out, 0),
    )


@router.post("/{session_id}/answer", response_model=PracticeAnswerResponse)
def submit_answer(
    session_id: str,
    body: AnswerRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    registry=Depends(get_registry),
    scheduler=Depends(get_scheduler),
    ability=Depends(get_ability),
):
    try:
        state = load_session_state(store, session_id)
    except Exception:
        raise HTTPException(404, "会话不存在")
    if not state or state.get("user_id") != user["id"]:
        raise HTTPException(404, "会话不存在")
    if state.get("phase") not in ("ready", "feedback"):
        raise HTTPException(400, "当前状态不可作答")

    skill = Skill(state.get("skill", Skill.grammar.value))
    plugin = registry.get(skill)

    # 主观题(写作:payload 无 answer 字段)走文本作答;选择题走下标。
    payload = state["current_payload"]
    is_subjective = "answer" not in payload
    if is_subjective:
        if body.answer_text is None or not body.answer_text.strip():
            raise HTTPException(400, "请填写作答内容")
        user_answer = body.answer_text
    else:
        if body.answer is None:
            raise HTTPException(400, "请选择一个答案")
        user_answer = body.answer

    result = grade_answer(
        store, plugin, scheduler, ability,
        user_id=user["id"],
        item_id=state["current_item_id"],
        payload=payload,
        user_answer=user_answer,
        latency_ms=body.latency_ms,
        skill=skill,
        item_difficulty=state.get("difficulty", 0.5),
    )

    correct_idx = payload.get("answer")
    grade = GradeOut(
        is_correct=result["is_correct"],
        score=result.get("score"),
        comment_zh=result.get("comment_zh", ""),
        errors=[ErrorOut(**e) for e in result.get("errors", [])],
        correct_index=correct_idx if result["is_correct"] is False else None,
        key_words=[KeyWordOut(**k) for k in result.get("key_words", [])],
    )
    if skill == Skill.listening and payload.get("transcript"):
        grade.transcript = payload["transcript"]

    state["last_result"] = result
    state["n_answered"] = state.get("n_answered", 0) + 1
    state["phase"] = "feedback"
    persist_session(store, user["id"], session_id, state)

    idx = state["current_index"]
    items = state["items"]
    is_last = idx >= len(items) - 1

    if is_last:
        state["phase"] = "done"
        persist_session(store, user["id"], session_id, state)
        stats = engine.stats(store, user_id=user["id"])
        return PracticeAnswerResponse(result=grade, done=True, stats=stats)

    nxt = items[idx + 1]
    state["current_index"] = idx + 1
    state["current_item_id"] = nxt["item_id"]
    state["current_payload"] = nxt["payload"]
    state["last_result"] = None
    state["phase"] = "ready"
    persist_session(store, user["id"], session_id, state)

    return PracticeAnswerResponse(
        result=grade,
        done=False,
        next_question=_question_out(state, idx + 1),
    )
