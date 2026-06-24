"""
ListeningPlugin —— 听力：理解题 / 听写 / 纯听。
模式 listening_mode:
  single | set | dictation | passive
语料 listening_source: ai | corpus
"""
from __future__ import annotations

import uuid
from typing import Optional

from ..contracts import (
    Skill, GenerateRequest, GeneratedItem, GradeRequest, GradeResult, ErrorDetail,
)
from .. import config, syntax_levels
from ..listening.grading import grade_dictation
from ..listening.repository import CorpusPassage, CorpusRepository

_GEN_SINGLE = """出 {n} 道英语听力理解题。{brief}
每题给一段可朗读的英文听力材料(2–4 句)+ 1 道四选一理解题。
返回 JSON：
{{"items":[{{"transcript":"...","stem":"...","options":["..","..","..",".."],"answer":<0-3>,
"explanation_zh":"...","concept_code":"listening.detail"}}]}}"""

_GEN_SET = """出若干套英语听力练习。{brief}
每套：一段英文(4–6 句)+ 2–3 道四选一。共 {n} 道题。
返回 JSON：{{"sets":[{{"transcript":"...","questions":[{{"stem":"...","options":[...],"answer":0,"explanation_zh":"..."}}]}}]}}"""

_GEN_DICTATION = """出 {n} 道英语听写短句。{brief}
每题一句可朗读英文(8–18 词),自然口语。
返回 JSON：{{"items":[{{"transcript":"<标准听写文本>"}}]}}"""


class ListeningPlugin:
    skill = Skill.listening

    def __init__(self, llm, tts=None, store=None):
        self.llm = llm
        self.tts = tts
        self.corpus_repo = CorpusRepository(store)

    def generate(self, req: GenerateRequest) -> list[GeneratedItem]:
        mode = (req.listening_mode or "single").lower()
        source = (req.listening_source or "ai").lower()
        if mode == "dictation":
            if source == "corpus":
                return self._generate_corpus_dictation(req)
            return self._generate_ai_dictation(req)
        if mode == "passive":
            return self._generate_passive(req)
        if source == "corpus":
            return self._generate_corpus(req, mode)
        if mode == "set":
            return self._generate_ai_set(req)
        return self._generate_ai_single(req)

    def _generate_ai_single(self, req: GenerateRequest) -> list[GeneratedItem]:
        prompt = _GEN_SINGLE.format(n=req.n_questions, brief=syntax_levels.prompt_brief(req.difficulty))
        data = self.llm.complete(system=config.TEACHER_PERSONA, messages=[{"role": "user", "content": prompt}])
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        for it in data.get("items", []):
            item = self._comprehension_item(it, req.difficulty, audio_cache, listening_mode="single")
            if item:
                out.append(item)
        return out[: req.n_questions]

    def _generate_ai_set(self, req: GenerateRequest) -> list[GeneratedItem]:
        prompt = _GEN_SET.format(n=req.n_questions, brief=syntax_levels.prompt_brief(req.difficulty))
        data = self.llm.complete(system=config.TEACHER_PERSONA, messages=[{"role": "user", "content": prompt}])
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        for block in data.get("sets", []):
            transcript = (block.get("transcript") or "").strip()
            if not transcript:
                continue
            passage_id = f"ai-{uuid.uuid4().hex[:10]}"
            questions = block.get("questions") or []
            set_size = len(questions)
            for idx, q in enumerate(questions, start=1):
                if len(out) >= req.n_questions:
                    break
                item = self._comprehension_item(
                    {**q, "transcript": transcript}, req.difficulty, audio_cache,
                    listening_mode="set", passage_id=passage_id, set_index=idx, set_size=set_size,
                )
                if item:
                    out.append(item)
            if len(out) >= req.n_questions:
                break
        return out[: req.n_questions]

    def _generate_ai_dictation(self, req: GenerateRequest) -> list[GeneratedItem]:
        prompt = _GEN_DICTATION.format(n=req.n_questions, brief=syntax_levels.prompt_brief(req.difficulty))
        data = self.llm.complete(system=config.TEACHER_PERSONA, messages=[{"role": "user", "content": prompt}])
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        for it in data.get("items", []):
            transcript = (it.get("transcript") or "").strip()
            if not transcript:
                continue
            item = self._dictation_item(transcript, req.difficulty, audio_cache, passage=None)
            if item:
                out.append(item)
        return out[: req.n_questions]

    def _generate_corpus_dictation(self, req: GenerateRequest) -> list[GeneratedItem]:
        passages = self._pick_passages(req)
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        for passage in passages:
            item = self._dictation_item(passage.transcript, passage.difficulty, audio_cache, passage=passage)
            if item:
                out.append(item)
            if len(out) >= req.n_questions:
                break
        return out[: req.n_questions]

    def _generate_passive(self, req: GenerateRequest) -> list[GeneratedItem]:
        passages = self._pick_passages(req)
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        for passage in passages:
            if len(out) >= req.n_questions:
                break
            payload = self._passage_base(passage, listening_mode="passive")
            payload.update({
                "item_type": "passive",
                "stem": "精听材料，听完后点击继续",
                "options": [],
            })
            self._attach_audio(payload, passage, audio_cache)
            out.append(GeneratedItem(
                skill=Skill.listening,
                payload=payload,
                est_difficulty=passage.difficulty,
                concept_code="listening.passive",
                search_text=passage.transcript,
            ))
        return out[: req.n_questions]

    def _generate_corpus(self, req: GenerateRequest, mode: str) -> list[GeneratedItem]:
        audio_cache: dict[str, dict] = {}
        out: list[GeneratedItem] = []
        used: set[str] = set()
        for passage in self._pick_passages(req):
            if passage.id in used:
                continue
            used.add(passage.id)
            questions = passage.questions if mode == "set" else passage.questions[:1]
            set_size = len(questions) or 1
            for idx, q in enumerate(questions, start=1):
                if len(out) >= req.n_questions:
                    break
                payload = self._passage_base(passage, listening_mode=mode)
                payload.update({
                    "item_type": "comprehension",
                    "stem": q.stem,
                    "options": q.options,
                    "answer": q.answer,
                    "explanation_zh": q.explanation_zh,
                    "set_index": idx,
                    "set_size": set_size,
                })
                self._attach_audio(payload, passage, audio_cache)
                out.append(GeneratedItem(
                    skill=Skill.listening,
                    payload=payload,
                    est_difficulty=passage.difficulty,
                    concept_code=q.concept_code,
                    search_text=self.to_search_text(payload),
                ))
            if len(out) >= req.n_questions or req.corpus_id:
                break
        if not req.corpus_id and len(out) < req.n_questions:
            for passage in self.corpus_repo.for_difficulty(req.difficulty, exclude=used):
                if passage.id in used:
                    continue
                used.add(passage.id)
                questions = passage.questions if mode == "set" else passage.questions[:1]
                set_size = len(questions) or 1
                for idx, q in enumerate(questions, start=1):
                    if len(out) >= req.n_questions:
                        break
                    payload = self._passage_base(passage, listening_mode=mode)
                    payload.update({
                        "item_type": "comprehension",
                        "stem": q.stem,
                        "options": q.options,
                        "answer": q.answer,
                        "explanation_zh": q.explanation_zh,
                        "set_index": idx,
                        "set_size": set_size,
                    })
                    self._attach_audio(payload, passage, audio_cache)
                    out.append(GeneratedItem(
                        skill=Skill.listening,
                        payload=payload,
                        est_difficulty=passage.difficulty,
                        concept_code=q.concept_code,
                        search_text=self.to_search_text(payload),
                    ))
                if len(out) >= req.n_questions:
                    break
        return out[: req.n_questions]

    def _pick_passages(self, req: GenerateRequest) -> list[CorpusPassage]:
        if req.corpus_id:
            p = self.corpus_repo.get(req.corpus_id)
            return [p] if p else []
        return self.corpus_repo.for_difficulty(req.difficulty)

    def _passage_base(self, passage: CorpusPassage, *, listening_mode: str) -> dict:
        return {
            "transcript": passage.transcript,
            "passage_id": passage.id,
            "source": passage.source,
            "source_title": passage.title,
            "source_label": passage.source_label,
            "listening_mode": listening_mode,
            "external_url": passage.external_url,
            "subtitle_cues": passage.subtitle_cues,
        }

    def _comprehension_item(
        self, it: dict, difficulty: float, audio_cache: dict[str, dict], *,
        listening_mode: str, passage_id: str | None = None,
        set_index: int = 1, set_size: int = 1, passage: CorpusPassage | None = None,
    ) -> GeneratedItem | None:
        try:
            transcript = (it.get("transcript") or "").strip()
            payload = {
                "item_type": "comprehension",
                "transcript": transcript,
                "stem": it["stem"],
                "options": it["options"],
                "answer": int(it["answer"]),
                "explanation_zh": it.get("explanation_zh", ""),
                "passage_id": passage_id or f"ai-{uuid.uuid4().hex[:10]}",
                "set_index": set_index,
                "set_size": set_size,
                "source": passage.source if passage else "ai",
                "source_title": passage.title if passage else "AI 生成",
                "listening_mode": listening_mode,
            }
            if passage:
                payload["external_url"] = passage.external_url
                payload["subtitle_cues"] = passage.subtitle_cues
        except (KeyError, TypeError, ValueError):
            return None
        self._attach_audio(payload, passage, audio_cache, transcript=transcript)
        return GeneratedItem(
            skill=Skill.listening,
            payload=payload,
            est_difficulty=difficulty,
            concept_code=it.get("concept_code"),
            search_text=self.to_search_text(payload),
        )

    def _dictation_item(
        self, transcript: str, difficulty: float, audio_cache: dict[str, dict],
        passage: CorpusPassage | None,
    ) -> GeneratedItem | None:
        if not transcript:
            return None
        payload = {
            "item_type": "dictation",
            "transcript": transcript,
            "reference_text": transcript,
            "stem": "听录音，输入你听到的英文",
            "options": [],
            "passage_id": passage.id if passage else f"ai-{uuid.uuid4().hex[:10]}",
            "source": passage.source if passage else "ai",
            "source_title": passage.title if passage else "AI 听写",
            "source_label": passage.source_label if passage else "听写",
            "listening_mode": "dictation",
        }
        if passage:
            payload["external_url"] = passage.external_url
            payload["subtitle_cues"] = passage.subtitle_cues
        self._attach_audio(payload, passage, audio_cache, transcript=transcript)
        return GeneratedItem(
            skill=Skill.listening,
            payload=payload,
            est_difficulty=difficulty,
            concept_code="listening.dictation",
            search_text=transcript,
        )

    def _attach_audio(
        self,
        payload: dict,
        passage: CorpusPassage | None,
        cache: dict[str, dict],
        *,
        transcript: str | None = None,
    ) -> None:
        transcript = transcript or payload.get("transcript") or ""
        if passage and passage.audio_url:
            payload["audio"] = {"url": passage.audio_url, "voice": "external", "speed": 1.0}
            cache[transcript] = payload["audio"]
            return
        if transcript in cache:
            payload["audio"] = cache[transcript]
            return
        if self.tts is None or not transcript:
            return
        ref = self.tts.synthesize(transcript)
        if ref is not None:
            payload["audio"] = ref.as_payload()
            cache[transcript] = payload["audio"]

    def grade(self, req: GradeRequest) -> GradeResult:
        p = req.item_payload
        item_type = p.get("item_type", "comprehension")

        if item_type == "passive":
            return GradeResult(
                is_correct=True,
                score=1.0,
                comment_zh="已完成精听，继续保持。",
            )

        if item_type == "dictation":
            ref = p.get("reference_text") or p.get("transcript") or ""
            user = str(req.user_answer or "")
            g = grade_dictation(ref, user, pass_threshold=config.LISTENING_PASS)
            comment = "听写正确！" if g["is_correct"] else f"听写得分 {g['score']*100:.0f}%，请对照原文。"
            return GradeResult(
                is_correct=g["is_correct"],
                score=g["score"],
                comment_zh=comment,
                errors=g["errors"],
                transcript=ref,
            )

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
