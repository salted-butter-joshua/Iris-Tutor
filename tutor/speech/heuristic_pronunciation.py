"""启发式发音评分 —— STT 转写 vs 参考句,词级对齐(WER)。Echoic 未部署时的 MVP。"""
from __future__ import annotations

import re

from .base import PronunciationProvider, PronunciationResult, WordScore, STTUnavailable
from .stt_service import STTService

_TOKEN = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?")


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text)]


def _align_scores(ref: list[str], hyp: list[str]) -> list[WordScore]:
    """简单逐位对齐;长度不等时标记 missing/extra。"""
    out: list[WordScore] = []
    n = max(len(ref), len(hyp))
    for i in range(n):
        r = ref[i] if i < len(ref) else None
        h = hyp[i] if i < len(hyp) else None
        if r is None and h:
            out.append(WordScore(word=h, score=40.0, issue="extra"))
        elif h is None and r:
            out.append(WordScore(word=r, score=0.0, issue="missing"))
        elif r == h:
            out.append(WordScore(word=r, score=95.0, issue="ok"))
        else:
            out.append(WordScore(word=r or h or "?", score=35.0, issue="mispronounced"))
    return out


class HeuristicPronunciation(PronunciationProvider):
    name = "heuristic"

    def __init__(self, stt: STTService | None = None):
        self.stt = stt or STTService()

    def available(self) -> bool:
        return self.stt.has_server_provider()

    def score(
        self, audio: bytes, *, reference: str, mime: str = "audio/webm", language: str = "en",
    ) -> PronunciationResult:
        ref_toks = _tokens(reference)
        if not ref_toks:
            raise STTUnavailable("参考文本为空")
        tr = self.stt.transcribe(audio, mime=mime, language=language)
        if not tr:
            raise STTUnavailable("无法转写录音,请检查 STT 或使用浏览器转写")
        hyp_toks = _tokens(tr.text)
        words = _align_scores(ref_toks, hyp_toks)
        overall = sum(w.score for w in words) / len(words) if words else 0.0
        return PronunciationResult(
            overall=round(overall, 1),
            words=words,
            transcript=tr.text,
            provider=self.name,
            reference=reference,
        )
