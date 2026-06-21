"""
ListeningPlugin —— 听力理解题。
出题:LLM 产听力材料 + 四选一理解题,再用 TTS 把材料合成音频(可降级)。
判分:确定性(答案已知,和 grammar/reading 同理)。
难度梯度复用 syntax_levels:难度↑ → 听力材料句子更长更复杂。

payload:
  transcript   听力原文(用于 TTS;无音频时供前端 Web Speech 兜底)
  audio        {url, voice, speed} 或缺省(降级)
  stem/options/answer/explanation_zh
"""
from __future__ import annotations

from ..contracts import (
    Skill, GenerateRequest, GeneratedItem, GradeRequest, GradeResult, ErrorDetail,
)
from .. import config, syntax_levels

_GEN_PROMPT = """出 {n} 道英语听力理解题。{brief}
每题给一段可朗读的英文听力材料(2–4 句,自然口语、像真实对话或独白)+ 1 道四选一理解题
(考查关键信息/细节/主旨/推断)。听力材料务必自然顺口,适合朗读。
返回 JSON：
{{"items":[{{"transcript":"<用于朗读的英文听力材料>","stem":"<理解题题干>",
"options":["..","..","..",".."],"answer":<0-3 正确项下标>,
"explanation_zh":"<中文解析：答案依据 + 关键听力点>",
"concept_code":"<如 listening.detail / listening.main_idea / listening.inference>"}}]}}"""


class ListeningPlugin:
    skill = Skill.listening

    def __init__(self, llm, tts=None):
        self.llm = llm        # interfaces.LLMClient
        self.tts = tts        # tts.TTSService | None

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
                    "transcript": it["transcript"],
                    "stem": it["stem"],
                    "options": it["options"],
                    "answer": int(it["answer"]),
                    "explanation_zh": it.get("explanation_zh", ""),
                }
            except (KeyError, TypeError, ValueError):
                continue  # 跳过模型偶发漏字段/格式错的题,不连累整批
            # 合成音频(失败/未配置 → audio 缺省,前端用 transcript 朗读兜底)。
            # 显式记录失败原因:之前是静默 None,出问题时只能凭空猜。
            if self.tts is not None:
                ref = self.tts.synthesize(payload["transcript"])
                if ref is not None:
                    payload["audio"] = ref.as_payload()
                else:
                    import logging
                    logging.getLogger("tutor.tts").warning(
                        "ListeningPlugin: synthesize 返回 None — provider/storage 未就绪或失败。"
                        " enabled=%s providers=%s",
                        self.tts.enabled(), [p.name for p in self.tts.providers],
                    )
            out.append(GeneratedItem(
                skill=Skill.listening,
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
                error_type="听力",
                note_zh=p.get("explanation_zh", ""),
            ))
        return GradeResult(
            is_correct=ok,
            comment_zh="听懂了，继续保持。" if ok else "答错了，已收进错题本。",
            errors=errors,
        )

    def to_search_text(self, item_payload: dict) -> str:
        parts = [
            item_payload.get("transcript", ""),
            item_payload.get("stem", ""),
            " ".join(item_payload.get("options", [])),
        ]
        return " ".join(parts).strip()
