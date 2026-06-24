"""
engine —— 把各组件串起来的核心逻辑。无交互(不 print / 不 input),
所以既能给 CLI 调,也能给测试直接调(用 mock LLM 即可验证整条链路)。
v0 是普通函数调用;v2 复杂了把这层换成 LangGraph,CLI 调用方式不变。
"""
from __future__ import annotations
from datetime import datetime, timezone

from .contracts import GenerateRequest, GradeRequest, Skill


def generate_practice(
    store,
    plugin,
    *,
    skill: Skill,
    difficulty: float,
    n: int,
    listening_mode: str | None = None,
    listening_source: str | None = None,
    corpus_id: str | None = None,
) -> list[dict]:
    """出题并存库,返回 [{item_id, payload}]。"""
    items = plugin.generate(GenerateRequest(
        skill=skill,
        difficulty=difficulty,
        n_questions=n,
        listening_mode=listening_mode,
        listening_source=listening_source,
        corpus_id=corpus_id,
    ))
    out = []
    for gi in items:
        item_id = store.save_item({
            "skill": gi.skill.value, "difficulty": gi.est_difficulty,
            "concept_code": gi.concept_code, "payload": gi.payload, "search_text": gi.search_text,
        })
        out.append({"item_id": item_id, "payload": gi.payload})
    return out


def submit_answer(store, plugin, scheduler, *, user_id: str, item_id: str,
                  payload: dict, user_answer, latency_ms: int = 0) -> dict:
    """判分 → 记 attempt → 错则进错题本。返回 GradeResult 的 dict。"""
    result = plugin.grade(GradeRequest(
        skill=plugin.skill, item_payload=payload, user_answer=user_answer))
    feedback = None
    if plugin.skill == Skill.writing or result.key_words:
        feedback = {
            "comment_zh": result.comment_zh,
            "key_words": [k.model_dump() for k in result.key_words],
            "errors": [e.model_dump() for e in result.errors],
        }
    attempt_id = store.log_attempt(user_id, {
        "item_id": item_id, "answer": user_answer,
        "is_correct": 1 if result.is_correct else 0 if result.is_correct is not None else None,
        "score": result.score, "latency_ms": latency_ms,
        "feedback": feedback,
    })
    # 选择题答错(is_correct False),或主观题(is_correct None)有修改建议 → 进错题本走 SRS。
    if result.is_correct is False or (result.is_correct is None and result.errors):
        box, nxt = scheduler.first_schedule()
        for err in result.errors:
            store.upsert_error(user_id, {
                "attempt_id": attempt_id, "item_id": item_id, "skill": plugin.skill.value,
                "error_type": err.error_type, "your_answer": err.original,
                "correct_answer": err.correction, "explanation_zh": err.note_zh,
                "concept_code": err.concept_code, "box": box, "next_review": nxt.isoformat(),
            })
    out = {
        "is_correct": result.is_correct, "score": result.score,
        "comment_zh": result.comment_zh,
        "errors": [e.model_dump() for e in result.errors],
        "key_words": [k.model_dump() for k in result.key_words],
    }
    if result.transcript:
        out["transcript"] = result.transcript
    return out


def get_due_reviews(store, *, user_id: str, limit: int = 20) -> list[dict]:
    return store.due_errors(user_id, datetime.now(timezone.utc), limit)


def apply_review(store, scheduler, *, error_id: str, box: int, remembered: bool) -> None:
    new_box, nxt = scheduler.on_review(box, remembered)
    store.update_error_schedule(error_id, new_box, nxt)


def stats(store, *, user_id: str) -> dict:
    attempts = store.recent_attempts(user_id, 10000)
    answered = [a for a in attempts if a["is_correct"] is not None]
    correct = sum(1 for a in answered if a["is_correct"])
    writing = store.writing_attempt_stats(user_id)
    vocab = store.vocab_stats(user_id)
    errors = store.all_errors(user_id)
    due = get_due_reviews(store, user_id=user_id, limit=10000)
    return {
        "answered": len(answered), "correct": correct,
        "accuracy": round(correct / len(answered) * 100) if answered else 0,
        "errors_total": len(errors), "errors_due": len(due),
        "mastered": sum(1 for e in errors if e["box"] >= 5),
        "writing_answered": writing["count"],
        "writing_avg_score": writing["avg_score"],
        "vocab_due": vocab["due"],
        "wordbook_count": vocab["total"],
    }
