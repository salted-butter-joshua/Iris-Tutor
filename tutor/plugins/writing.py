"""
WritingPlugin —— 写作题(主观题)。
出题:LLM 给写作任务(情景 + 中文要求),难度↑ 要求句子更复杂(复用 syntax_levels)。
判分:**非确定性** —— LLM 按固定 rubric 评分,返回 0–1 分 + 中文总评 + 逐条修改建议。
  is_correct = None(不是对错题),score 驱动能力;逐条建议进错题本走 SRS。

payload:
  stem        写作任务(英文情景/题目,前端作为题干展示)
  guidance    中文要求(要点、需用到的结构)
  min_words   建议最少词数
  options     []  (写作无选项;保持与 QuestionPayload 兼容)
"""
from __future__ import annotations

import json

from ..contracts import (
    Skill, GenerateRequest, GeneratedItem, GradeRequest, GradeResult, ErrorDetail, KeyWordDetail,
)
from .. import config, syntax_levels

_GEN_PROMPT = """出 {n} 道英语写作题。{brief}
每题给一个写作任务(情景/话题)和中文写作要求,适合写约 {wmin} 词以上的短文。
返回 JSON：
{{"items":[{{"prompt":"<英文写作任务/情景,一两句话>","guidance":"<中文要求:要点、建议用到的句法结构>",
"min_words":<建议最少词数,整数>,"concept_code":"<如 writing.email / writing.opinion / writing.narrative>"}}]}}"""

_GRADE_SYS = (
    config.TEACHER_PERSONA
    + "\n\n你在批改学生的英语写作。严格、客观、可操作,按统一 rubric 评分,不随意打分。"
)

_GRADE_PROMPT = """请按 rubric 批改下面的写作并返回 JSON。
写作任务:{task}
要求:{guidance}
学生作文:
\"\"\"{answer}\"\"\"

rubric(综合给一个 0–1 的总分):语法准确、用词地道、句子复杂度是否达到目标难度、行文连贯、是否切题。
返回 JSON：
{{"score":<0到1的总评分>,"comment_zh":"<2-3 句中文总评:先肯定亮点,再点主要问题>",
"key_words":[{{"word":"<重点词>","pos":"<词性>","definition":"<中文释义>","example":"<英文例句>"}}],
"items":[{{"original":"<学生原句或问题处>","better":"<改进版>","note_zh":"<中文说明:为什么改>","type":"<语法/用词/连贯/结构>"}}]}}
建议 3–6 条修改建议;key_words 给 2–5 个与题目相关的重点词(释义用中文);若作文很好可少给。"""


class WritingPlugin:
    skill = Skill.writing

    def __init__(self, llm):
        self.llm = llm

    def generate(self, req: GenerateRequest) -> list[GeneratedItem]:
        lv = syntax_levels.level_for(req.difficulty)
        wmin = 40 + int(req.difficulty * 80)  # 难度↑ 篇幅要求↑
        prompt = _GEN_PROMPT.format(
            n=req.n_questions,
            brief=syntax_levels.prompt_brief(req.difficulty),
            wmin=wmin,
        )
        data = self.llm.complete(
            system=config.TEACHER_PERSONA,
            messages=[{"role": "user", "content": prompt}],
        )
        out: list[GeneratedItem] = []
        for it in data.get("items", []):
            try:
                payload = {
                    "stem": it["prompt"],
                    "options": [],
                    "guidance": it.get("guidance", ""),
                    "min_words": int(it.get("min_words", wmin)),
                    "target_cefr": lv.cefr,
                }
            except (KeyError, TypeError, ValueError):
                continue  # 跳过模型偶发漏字段/格式错的题,不连累整批
            out.append(GeneratedItem(
                skill=Skill.writing,
                payload=payload,
                est_difficulty=req.difficulty,
                concept_code=it.get("concept_code"),
                search_text=(payload["stem"] + " " + payload["guidance"]).strip(),
            ))
        return out

    def grade(self, req: GradeRequest) -> GradeResult:
        p = req.item_payload
        answer = (req.user_answer or "")
        if isinstance(answer, str):
            answer = answer.strip()
        if not answer:
            return GradeResult(
                is_correct=None, score=0.0,
                comment_zh="还没有看到你的作文,先写几句再提交吧。", errors=[],
            )
        prompt = _GRADE_PROMPT.format(
            task=p.get("stem", ""), guidance=p.get("guidance", ""), answer=answer)
        data = self.llm.complete(
            system=_GRADE_SYS, messages=[{"role": "user", "content": prompt}])

        score = _clamp01(_to_float(data.get("score"), 0.0))
        errors = []
        for it in data.get("items", []):
            if not it.get("original") or not it.get("better"):
                continue
            errors.append(ErrorDetail(
                original=str(it["original"]),
                correction=str(it["better"]),
                error_type=str(it.get("type", "写作")),
                note_zh=str(it.get("note_zh", "")),
            ))
        key_words = []
        for kw in data.get("key_words", []):
            if not kw.get("word"):
                continue
            key_words.append(KeyWordDetail(
                word=str(kw["word"]),
                pos=str(kw.get("pos", "")),
                definition=str(kw.get("definition", "")),
                example=str(kw.get("example", "")),
            ))
        return GradeResult(
            is_correct=None,                 # 主观题:不判对错,看分数与建议
            score=score,
            comment_zh=str(data.get("comment_zh", "")),
            errors=errors,
            key_words=key_words,
        )

    def to_search_text(self, item_payload: dict) -> str:
        return (item_payload.get("stem", "") + " " + item_payload.get("guidance", "")).strip()


def _to_float(v, default: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))
