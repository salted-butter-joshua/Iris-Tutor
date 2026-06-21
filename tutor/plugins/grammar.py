"""
GrammarPlugin —— 实现 interfaces.ActivityPlugin。
v0 第一个题型。出题用 LLM;判分是确定性的(选择题答案已知,不必再调模型)。
要加新题型 = 照着这个再写一个,注册即用,核心不动。
"""
from __future__ import annotations

from ..contracts import (
    Skill, GenerateRequest, GeneratedItem, GradeRequest, GradeResult, ErrorDetail,
)
from .. import config, syntax_levels

_GEN_PROMPT = """出 {n} 道英语语法选择题。{brief}
每题 4 个选项、唯一正确答案,正确句子须体现上述句法复杂度。返回 JSON：
{{"items":[{{"stem":"<带空或待选的英文句子/题干>","options":["..","..","..",".."],
"answer":<0-3 正确项下标>,"explanation_zh":"<中文解析：为什么这个对、别的错，并点出考查的句法结构>",
"concept_code":"<如 syntax.relative_clause / grammar.tense / grammar.preposition>"}}]}}"""


class GrammarPlugin:
    skill = Skill.grammar

    def __init__(self, llm):
        self.llm = llm  # interfaces.LLMClient

    def generate(self, req: GenerateRequest) -> list[GeneratedItem]:
        prompt = _GEN_PROMPT.format(
            n=req.n_questions, brief=syntax_levels.prompt_brief(req.difficulty))
        data = self.llm.complete(
            system=config.TEACHER_PERSONA,
            messages=[{"role": "user", "content": prompt}],
        )
        out: list[GeneratedItem] = []
        for it in data.get("items", []):
            try:
                payload = {
                    "stem": it["stem"], "options": it["options"],
                    "answer": int(it["answer"]), "explanation_zh": it.get("explanation_zh", ""),
                }
            except (KeyError, TypeError, ValueError):
                continue  # 跳过模型偶发漏字段/格式错的题,不连累整批
            out.append(GeneratedItem(
                skill=Skill.grammar,
                payload=payload,
                est_difficulty=req.difficulty,
                concept_code=it.get("concept_code"),
                search_text=self.to_search_text(payload),
            ))
        return out

    def grade(self, req: GradeRequest) -> GradeResult:
        p = req.item_payload
        correct = int(p["answer"])
        picked = int(req.user_answer)
        ok = picked == correct
        errors = []
        if not ok:
            errors.append(ErrorDetail(
                original=p["options"][picked] if 0 <= picked < len(p["options"]) else str(picked),
                correction=p["options"][correct],
                error_type="语法",
                note_zh=p.get("explanation_zh", ""),
            ))
        return GradeResult(
            is_correct=ok,
            comment_zh="答对了，继续保持。" if ok else "答错了，已收进错题本。",
            errors=errors,
        )

    def to_search_text(self, item_payload: dict) -> str:
        return (item_payload.get("stem", "") + " " + " ".join(item_payload.get("options", []))).strip()
