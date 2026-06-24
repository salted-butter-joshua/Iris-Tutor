"""
练习会话 LangGraph —— plan → generate → grade → feedback → route。
确定性路由由边条件决定，LLM 仅在 generate 节点（经 plugin）调用。
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..ability import EloAbilityModel
from ..contracts import Skill
from ..graph.state import PracticeState
from .. import engine


def build_practice_graph(store, plugin, scheduler, ability: EloAbilityModel):
    """编译练习图。checkpointer 由调用方注入。"""

    def select_difficulty(state: PracticeState) -> PracticeState:
        skill = Skill(state.get("skill", "grammar"))
        diff = ability.select_difficulty(state["user_id"], skill)
        return {**state, "difficulty": diff, "phase": "generating"}

    def generate_questions(state: PracticeState) -> PracticeState:
        skill = Skill(state["skill"])
        n = state["n_total"]
        gen_kw: dict[str, Any] = {}
        if skill == Skill.listening:
            if state.get("listening_mode"):
                gen_kw["listening_mode"] = state["listening_mode"]
            if state.get("listening_source"):
                gen_kw["listening_source"] = state["listening_source"]
            if state.get("corpus_id"):
                gen_kw["corpus_id"] = state["corpus_id"]
        rows = engine.generate_practice(
            store, plugin, skill=skill, difficulty=state["difficulty"], n=n, **gen_kw,
        )
        items = [{"item_id": r["item_id"], "payload": r["payload"]} for r in rows]
        if not items:
            return {**state, "phase": "done", "error": "出题失败，请重试"}
        first = items[0]
        return {
            **state,
            "items": items,
            "current_index": 0,
            "current_item_id": first["item_id"],
            "current_payload": first["payload"],
            "n_answered": 0,
            "phase": "ready",
        }

    def prepare_feedback(state: PracticeState) -> PracticeState:
        return {**state, "phase": "feedback"}

    def advance_or_done(state: PracticeState) -> PracticeState:
        idx = state["current_index"] + 1
        items = state["items"]
        if idx >= len(items):
            return {**state, "phase": "done", "current_index": idx}
        nxt = items[idx]
        return {
            **state,
            "current_index": idx,
            "current_item_id": nxt["item_id"],
            "current_payload": nxt["payload"],
            "last_result": None,
            "phase": "ready",
        }

    g = StateGraph(PracticeState)
    g.add_node("select_difficulty", select_difficulty)
    g.add_node("generate_questions", generate_questions)
    g.add_node("prepare_feedback", prepare_feedback)
    g.add_node("advance_or_done", advance_or_done)

    g.set_entry_point("select_difficulty")
    g.add_edge("select_difficulty", "generate_questions")
    g.add_edge("generate_questions", END)
    g.add_edge("prepare_feedback", "advance_or_done")
    g.add_edge("advance_or_done", END)

    return g.compile()


def grade_answer(
    store,
    plugin,
    scheduler,
    ability: EloAbilityModel,
    *,
    user_id: str,
    item_id: str,
    payload: dict,
    user_answer: Any,
    latency_ms: int = 0,
    skill: Skill = Skill.grammar,
    item_difficulty: float = 0.5,
) -> dict[str, Any]:
    """判分节点逻辑（选择题确定性；写作经 plugin 调 LLM。可在图外直接调）。"""
    from .. import config

    result = engine.submit_answer(
        store, plugin, scheduler,
        user_id=user_id, item_id=item_id, payload=payload,
        user_answer=user_answer, latency_ms=latency_ms,
    )
    if result.get("is_correct") is not None:
        # 选择题:对/错直接更新 Elo。
        ability.update(user_id, skill, item_difficulty, bool(result["is_correct"]))
    elif result.get("score") is not None:
        # 主观题(写作/听写):score ≥ 阈值记作达标。
        threshold = config.LISTENING_PASS if skill == Skill.listening else config.WRITING_PASS
        ability.update(user_id, skill, item_difficulty, result["score"] >= threshold)
    return result


def persist_session(store, user_id: str, session_id: str, state: PracticeState) -> None:
    serializable = {k: v for k, v in state.items() if k != "error"}
    store.save_session(user_id, {
        "id": session_id,
        "plan": ["practice"],
        "state": serializable,
    })


def load_session_state(store, session_id: str) -> PracticeState:
    row = store.load_session(session_id)
    return row.get("state") or {}
