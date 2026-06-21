from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ...contracts import Skill
from ... import engine
from ..deps import get_current_user, get_store
from ..schemas import StatsOut

router = APIRouter(prefix="/api/stats", tags=["stats"])

_FOUR_SKILLS = (
    Skill.grammar,
    Skill.listening,
    Skill.speaking,
    Skill.reading,
    Skill.writing,
)


@router.get("", response_model=StatsOut)
def stats(
    user: Annotated[dict, Depends(get_current_user)],
    store=Depends(get_store),
):
    s = engine.stats(store, user_id=user["id"])
    abilities = {
        f"ability_{sk.value}": store.get_ability(user["id"], "skill", sk.value)
        for sk in _FOUR_SKILLS
    }
    return StatsOut(**s, **abilities)
