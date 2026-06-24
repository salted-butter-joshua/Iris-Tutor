"""听写判分 —— 归一化 + 词级 diff + WER（确定性，不用 LLM）。"""
from __future__ import annotations

import difflib
import re
from typing import Any

from ..contracts import ErrorDetail

_CONTRACTIONS = {
    "it's": "it is",
    "that's": "that is",
    "what's": "what is",
    "don't": "do not",
    "can't": "cannot",
    "won't": "will not",
    "i'm": "i am",
    "you're": "you are",
    "they're": "they are",
    "we're": "we are",
}


def normalize_text(text: str) -> list[str]:
    s = text.lower().strip()
    for k, v in _CONTRACTIONS.items():
        s = re.sub(rf"\b{re.escape(k)}\b", v, s)
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.split() if s else []


def grade_dictation(reference: str, user: str, *, pass_threshold: float = 0.85) -> dict[str, Any]:
    ref_tokens = normalize_text(reference)
    user_tokens = normalize_text(user)
    if not ref_tokens:
        return {
            "score": 0.0,
            "is_correct": False,
            "wer": 1.0,
            "errors": [ErrorDetail(original=user or "(空)", correction="", error_type="听写", note_zh="参考答案为空")],
        }
    sm = difflib.SequenceMatcher(None, user_tokens, ref_tokens)
    errors: list[ErrorDetail] = []
    for tag, _i1, _i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        ref_slice = ref_tokens[j1:j2]
        if tag == "replace":
            user_slice = user_tokens[_i1:_i2]
            for u, r in zip(user_slice, ref_slice):
                errors.append(ErrorDetail(
                    original=u, correction=r, error_type="听辨", note_zh="",
                ))
            if len(user_slice) > len(ref_slice):
                for u in user_slice[len(ref_slice):]:
                    errors.append(ErrorDetail(original=u, correction="(去掉)", error_type="多词", note_zh=""))
            elif len(ref_slice) > len(user_slice):
                for r in ref_slice[len(user_slice):]:
                    errors.append(ErrorDetail(original="(漏)", correction=r, error_type="漏词", note_zh=""))
        elif tag == "delete":
            for r in ref_slice:
                errors.append(ErrorDetail(original="(漏)", correction=r, error_type="漏词", note_zh=""))
        elif tag == "insert":
            for u in user_tokens[_i1:_i2]:
                errors.append(ErrorDetail(original=u, correction="(去掉)", error_type="多词", note_zh=""))

    edits = sum(1 for tag, *_ in sm.get_opcodes() if tag != "equal")
    wer = edits / max(len(ref_tokens), 1)
    score = max(0.0, min(1.0, 1.0 - wer))
    perfect = user_tokens == ref_tokens
    return {
        "score": score,
        "is_correct": perfect or score >= pass_threshold,
        "wer": wer,
        "errors": errors,
    }
