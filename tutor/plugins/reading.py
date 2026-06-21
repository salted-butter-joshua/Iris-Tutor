"""ReadingPlugin —— 篇章阅读 + 选择题 MVP。"""
from __future__ import annotations

from ..contracts import (
    Skill, GenerateRequest, GeneratedItem, GradeRequest, GradeResult, ErrorDetail,
)
from .. import config, syntax_levels

_GEN_PROMPT = """出 {n} 道英语阅读理解题。{brief}
每题包含：短篇章（80–150 词，篇章中的句子须体现上述句法复杂度）+ 1 道四选一理解/词汇题。
返回 JSON：
{{"items":[{{"passage":"<英文短文>","stem":"<关于短文的选择题题干>",
"options":["..","..","..",".."],"answer":<0-3>,"explanation_zh":"<中文解析>",
"concept_code":"<如 reading.main_idea / reading.vocab / syntax.relative_clause，可选>"}}]}}"""


class ReadingPlugin:
    skill = Skill.reading

    def __init__(self, llm):
        self.llm = llm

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
                    "passage": it["passage"],
                    "stem": it["stem"],
                    "options": it["options"],
                    "answer": int(it["answer"]),
                    "explanation_zh": it.get("explanation_zh", ""),
                }
            except (KeyError, TypeError, ValueError):
                continue  # 跳过模型偶发漏字段/格式错的题,不连累整批
            out.append(GeneratedItem(
                skill=Skill.reading,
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
                error_type="阅读",
                note_zh=p.get("explanation_zh", ""),
            ))
        return GradeResult(
            is_correct=ok,
            comment_zh="理解正确，继续保持。" if ok else "答错了，已收进错题本。",
            errors=errors,
        )

    def to_search_text(self, item_payload: dict) -> str:
        parts = [
            item_payload.get("passage", ""),
            item_payload.get("stem", ""),
            " ".join(item_payload.get("options", [])),
        ]
        return " ".join(parts).strip()
