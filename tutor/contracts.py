"""
角色 I/O 契约 —— 地基。所有跨组件传递的数据都走这里(带版本号)。
v0 用 pydantic 做轻校验;LLM 的出入参也最终归一到这些模型上,
后续换模型/换实现只要仍产出这些契约,上层就不用动。

设计原则:契约是"接缝处的语言",尽量稳定;字段只增不删(加版本号)。
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

CONTRACTS_VERSION = "0"


class Skill(str, Enum):
    """题型 / 能力维度。v0 只实装 grammar 与 speaking,其余为后续题型预留。"""
    grammar = "grammar"
    speaking = "speaking"
    listening = "listening"
    reading = "reading"
    vocab = "vocab"
    writing = "writing"


class Affect(str, Enum):
    """情绪状态(后续 AffectEstimator 产出;v0 仅占位)。"""
    engaged = "engaged"
    neutral = "neutral"
    frustrated = "frustrated"
    bored = "bored"
    tired = "tired"


# ---------- 出题 ----------
class GenerateRequest(BaseModel):
    skill: Skill
    difficulty: float = 0.5            # 0 最易、1 最难
    n_questions: int = 5
    concept_code: Optional[str] = None  # 限定考点(可选)
    # 听力扩展：single=一段一题, set=一段多题; source=ai|corpus
    listening_mode: Optional[str] = None
    listening_source: Optional[str] = None
    corpus_id: Optional[str] = None


class GeneratedItem(BaseModel):
    """一道题。payload 的结构由题型自定(grammar 用 stem/options/answer/...)。"""
    skill: Skill
    payload: dict
    est_difficulty: float = 0.5
    concept_code: Optional[str] = None
    search_text: Optional[str] = None   # 供后续语义检索;v0 仅存库


# ---------- 判分 ----------
class ErrorDetail(BaseModel):
    """一个具体错误点 —— 错题本与纠错共用。"""
    original: str                       # 学生写/选的(问题处)
    correction: str                     # 正确说法
    error_type: str = ""                # 如 "语法"/"介词搭配"
    note_zh: str = ""                   # 中文说明
    concept_code: Optional[str] = None


class KeyWordDetail(BaseModel):
    """写作批改或词汇模块使用的重点词。"""
    word: str
    pos: str = ""
    definition: str = ""
    example: str = ""


class WordDefinition(BaseModel):
    """查词 API 归一化结果。"""
    word: str
    phonetic: str = ""
    pos: str = ""
    definition: str = ""
    example: str = ""
    audio_url: Optional[str] = None


class GradeRequest(BaseModel):
    skill: Skill
    item_payload: dict
    user_answer: object = None          # 选择题为下标 int;主观题为文本


class GradeResult(BaseModel):
    # True 对 / False 错 / None 不判定(如纯主观,只给反馈)
    is_correct: Optional[bool] = None
    score: Optional[float] = None
    comment_zh: str = ""
    errors: list[ErrorDetail] = Field(default_factory=list)
    transcript: Optional[str] = None          # 听力提交后下发原文
    key_words: list[KeyWordDetail] = Field(default_factory=list)


# ---------- 对话 ----------
class Correction(BaseModel):
    """自然纠错(recast):对话里顺手把学生的错改对。"""
    original: str
    better: str
    note_zh: str


class TeacherTurnRequest(BaseModel):
    history: list[dict]                 # [{"role":"user/assistant","content":"..."}]
    nudge: Optional[str] = None         # 上层给的引导提示(如"该练过去式了")
    affect: Optional[Affect] = None     # 学生当前情绪(后续接入)


class TeacherTurn(BaseModel):
    reply_en: str
    correction: Optional[Correction] = None
    suggest_break: bool = False
