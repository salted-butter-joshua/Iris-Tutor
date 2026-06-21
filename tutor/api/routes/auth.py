from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from ...contracts import Skill, TeacherTurnRequest
from ... import engine
from ..auth import create_access_token, hash_password, verify_password
from ..deps import get_ability, get_current_user, get_registry, get_scheduler, get_store, get_teacher
from ..schemas import (
    ChatRequest,
    ChatResponse,
    CorrectionOut,
    LoginRequest,
    RegisterRequest,
    StatsOut,
    TokenResponse,
    UserOut,
)
from ...graph.practice_graph import grade_answer, load_session_state, persist_session
from ...graph.practice_graph import build_practice_graph
from ...graph.state import PracticeState

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
def register(body: RegisterRequest, store=Depends(get_store)):
    try:
        uid = store.create_user(body.handle, hash_password(body.password))
    except ValueError as e:
        if str(e) == "handle_taken":
            raise HTTPException(status.HTTP_409_CONFLICT, "昵称已被占用")
        raise
    user = store.get_user(uid)
    token = create_access_token(uid, body.handle)
    return TokenResponse(
        access_token=token,
        user=UserOut(id=uid, handle=body.handle, level=user["level"]),
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, store=Depends(get_store)):
    user = store.get_user_by_handle(body.handle)
    if not user or not verify_password(body.password, user.get("password_hash") or ""):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "昵称或密码错误")
    token = create_access_token(user["id"], user["handle"])
    return TokenResponse(
        access_token=token,
        user=UserOut(id=user["id"], handle=user["handle"], level=user["level"]),
    )


@router.get("/me", response_model=UserOut)
def me(user: Annotated[dict, Depends(get_current_user)]):
    return UserOut(id=user["id"], handle=user["handle"], level=user["level"])
