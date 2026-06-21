"""
syntax_levels —— 难度 → 句法复杂度 的映射(纯确定性,无 LLM)。

设计铁律:难度梯度由代码算,LLM 只按约束出题。
把 difficulty(0–1)翻译成:CEFR 档 + 目标句法结构 + 最小句长 + 从句数 + 考点候选,
拼成一段可直接注入出题 prompt 的中文 brief。

各题型(grammar / reading / listening / writing)共用,保证"难度↑ → 句子更长更难"
在所有 skill 上行为一致、可复现、可审计。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SyntaxLevel:
    lo: float                       # 难度区间 [lo, hi)
    hi: float
    cefr: str                       # 对应 CEFR 档
    syntax_desc: str                # 目标句法结构(写进 prompt 的中文描述)
    min_words: int                  # 每句最小词数
    min_clauses: int                # 每句最少从句数(0 = 简单/并列句为主)
    concepts: tuple[str, ...]       # 建议的 concept_code(供 LLM 标注与错题归类)


# 按 lo 升序;最后一档 hi=1.0 含 1.0。对齐方案里的难度梯度表。
LEVELS: tuple[SyntaxLevel, ...] = (
    SyntaxLevel(
        0.0, 0.3, "B1",
        "以简单句、并列句为主,时态/语态清晰,避免多重嵌套",
        8, 0, ("syntax.simple", "syntax.compound"),
    ),
    SyntaxLevel(
        0.3, 0.55, "B2",
        "复合句,含单一从句(定语从句/状语从句/宾语从句之一)",
        14, 1, ("syntax.relative_clause", "syntax.adverbial_clause", "syntax.noun_clause"),
    ),
    SyntaxLevel(
        0.55, 0.8, "B2–C1",
        "多重从句嵌套,使用非谓语(分词/不定式/独立主格)与被动语态",
        18, 2, ("syntax.participle", "syntax.passive", "syntax.nonfinite"),
    ),
    SyntaxLevel(
        0.8, 1.01, "C1+",
        "长难句:倒装/强调句(cleft)/虚拟语气/插入语,以及多重从句深度嵌套",
        24, 3, ("syntax.inversion", "syntax.cleft", "syntax.subjunctive"),
    ),
)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def level_for(difficulty: float) -> SyntaxLevel:
    """返回 difficulty 落在的句法档位。"""
    d = _clamp01(difficulty)
    for lv in LEVELS:
        if lv.lo <= d < lv.hi:
            return lv
    return LEVELS[-1]  # 理论上不会走到,兜底最高档


def prompt_brief(difficulty: float) -> str:
    """把难度翻译成可注入出题 prompt 的一段中文约束。"""
    lv = level_for(difficulty)
    clause_req = (
        f"每句至少包含 {lv.min_clauses} 个从句" if lv.min_clauses
        else "以简单句/并列句为主"
    )
    return (
        f"目标难度系数 {round(_clamp01(difficulty), 2)}(0 最易、1 最难),"
        f"对应 CEFR {lv.cefr}。"
        f"句子复杂度要求:{lv.syntax_desc};{clause_req},每句不少于 {lv.min_words} 词。"
        f"考查的句法结构请在解析中点明,concept_code 优先取:{', '.join(lv.concepts)}。"
    )
