"""Teacher —— 实现 interfaces.Teacher。自由对话 + 自然纠错(recast)。"""
from __future__ import annotations
from typing import Optional

from .contracts import TeacherTurnRequest, TeacherTurn, Correction
from . import config


class Teacher:
    def __init__(self, llm):
        self.llm = llm

    def respond(self, req: TeacherTurnRequest) -> TeacherTurn:
        nudge = f"\n引导提示：{req.nudge}" if req.nudge else ""
        affect = f"\n学生当前状态：{req.affect.value}" if req.affect else ""
        sys = config.TEACHER_PERSONA + (
            "\n\n现在与学生自由对话。每轮返回 JSON："
            '{"reply_en":"<英文回复，1-3 句，B1-B2，自然、有追问>",'
            '"correction":{"has":<true/false>,"original":"<学生原句问题处>",'
            '"better":"<改对>","note_zh":"<中文说明>"},'
            '"suggest_break":<true/false，学生累了/烦了可建议歇歇或换轻松话题>}'
            + affect + nudge
        )
        data = self.llm.complete(system=sys, messages=req.history)
        corr = None
        c = data.get("correction")
        if c and c.get("has"):
            corr = Correction(original=c["original"], better=c["better"], note_zh=c["note_zh"])
        return TeacherTurn(
            reply_en=data["reply_en"],
            correction=corr,
            suggest_break=bool(data.get("suggest_break", False)),
        )
