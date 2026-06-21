from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ...contracts import Skill, TeacherTurnRequest
from ..deps import get_current_user, get_store, get_teacher
from ..schemas import ChatRequest, ChatResponse, CorrectionOut

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
    teacher=Depends(get_teacher),
):
    history = list(body.history)
    history.append({"role": "user", "content": body.message})
    turn = teacher.respond(TeacherTurnRequest(history=history))
    history.append({"role": "assistant", "content": turn.reply_en})

    correction = None
    if turn.correction:
        c = turn.correction
        correction = CorrectionOut(original=c.original, better=c.better, note_zh=c.note_zh)
        from datetime import datetime, timezone
        from ...scheduler import LeitnerScheduler
        sched = LeitnerScheduler()
        box, nxt = sched.first_schedule()
        store.upsert_error(user["id"], {
            "skill": Skill.speaking.value,
            "error_type": "对话纠错",
            "your_answer": c.original,
            "correct_answer": c.better,
            "explanation_zh": c.note_zh,
            "box": box,
            "next_review": nxt.isoformat(),
        })

    return ChatResponse(
        reply_en=turn.reply_en,
        correction=correction,
        suggest_break=turn.suggest_break,
        history=history,
    )
