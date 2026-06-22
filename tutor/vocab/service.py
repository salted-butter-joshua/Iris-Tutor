"""查词 —— Free Dictionary API + 本地缓存。"""
from __future__ import annotations

import re

import httpx

from ..contracts import WordDefinition

_DICT_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
_WORD_RE = re.compile(r"^[a-zA-Z'-]+$")


def normalize_word(raw: str) -> str:
    return raw.strip().lower().strip(".,!?;:\"'()[]")


def lookup_word(store, word: str) -> WordDefinition | None:
    """查词;命中缓存则直接返回。"""
    w = normalize_word(word)
    if not w or not _WORD_RE.match(w):
        return None

    cached = store.get_word_cache(w)
    if cached:
        return WordDefinition(**cached)

    try:
        with httpx.Client(timeout=10.0) as client:
            res = client.get(_DICT_URL.format(word=w))
            if res.status_code == 404:
                return None
            res.raise_for_status()
            entries = res.json()
    except Exception:
        return None

    if not entries:
        return None

    entry = entries[0]
    phonetic = ""
    if entry.get("phonetic"):
        phonetic = entry["phonetic"]
    elif entry.get("phonetics"):
        for p in entry["phonetics"]:
            if p.get("text"):
                phonetic = p["text"]
                break

    audio_url = None
    for p in entry.get("phonetics", []):
        if p.get("audio"):
            audio_url = p["audio"]
            break

    pos = ""
    definition = ""
    example = ""
    for meaning in entry.get("meanings", []):
        pos = meaning.get("partOfSpeech", "") or pos
        for d in meaning.get("definitions", []):
            if d.get("definition"):
                definition = d["definition"]
                example = d.get("example") or ""
                break
        if definition:
            break

    if not definition:
        return None

    result = WordDefinition(
        word=w,
        phonetic=phonetic,
        pos=pos,
        definition=definition,
        example=example,
        audio_url=audio_url,
    )
    store.save_word_cache(w, result.model_dump())
    return result
