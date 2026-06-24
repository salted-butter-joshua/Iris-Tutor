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


def _client_payload(payload: dict) -> dict:
    """下发给前端的 payload：听写/有音频时隐藏原文。"""
    p = dict(payload)
    p.pop("reference_text", None)
    item_type = p.get("item_type", "comprehension")
    if item_type in ("dictation", "passive", "comprehension") and p.get("audio"):
        p.pop("transcript", None)
    return p


def _question_out(state: dict, index: int) -> QuestionOut:
    payload = _client_payload(state["current_payload"])
    return QuestionOut(
        item_id=state["current_item_id"],
        payload=QuestionPayload(
            stem=payload.get("stem", ""),
            options=payload.get("options") or [],
            passage=payload.get("passage"),
            transcript=payload.get("transcript"),
            audio=payload.get("audio"),
            guidance=payload.get("guidance"),
            min_words=payload.get("min_words"),
            passage_id=payload.get("passage_id"),
            set_index=payload.get("set_index"),
            set_size=payload.get("set_size"),
            source=payload.get("source"),
            source_title=payload.get("source_title"),
            source_label=payload.get("source_label"),
            listening_mode=payload.get("listening_mode"),
            item_type=payload.get("item_type"),
            external_url=payload.get("external_url"),
            subtitle_cues=payload.get("subtitle_cues"),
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
    if skill == Skill.listening:
        init["listening_mode"] = body.listening_mode or "single"
        init["listening_source"] = body.listening_source or "ai"
        if body.corpus_id:
            init["corpus_id"] = body.corpus_id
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

    payload = state["current_payload"]
    item_type = payload.get("item_type", "comprehension")
    is_passive = item_type == "passive"
    is_dictation = item_type == "dictation"
    is_subjective = is_passive or is_dictation or "answer" not in payload

    if is_passive:
        user_answer = body.answer_text or ""
    elif is_dictation:
        if body.answer_text is None or not body.answer_text.strip():
            raise HTTPException(400, "请输入听写内容")
        user_answer = body.answer_text
    elif is_subjective:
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
        correct_index=correct_idx if result.get("is_correct") is False and not is_dictation else None,
        key_words=[KeyWordOut(**k) for k in result.get("key_words", [])],
        dictation_score=result.get("score") if is_dictation else None,
    )
    ref_text = payload.get("reference_text") or payload.get("transcript")
    if skill == Skill.listening and ref_text:
        grade.transcript = result.get("transcript") or ref_text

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
