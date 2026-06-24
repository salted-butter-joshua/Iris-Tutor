"""查词 —— 多源词典 + 本地缓存（通用生词加载）。"""
from __future__ import annotations

import logging
import re
import time
from typing import Optional

import httpx

from ..contracts import WordDefinition

_log = logging.getLogger(__name__)

_DICT_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
_DATAMUSE_URL = "https://api.datamuse.com/words"
_WORD_RE = re.compile(r"^[a-zA-Z'-]+$")
_POS_MAP = {
    "n": "noun",
    "v": "verb",
    "adj": "adjective",
    "adv": "adverb",
    "prep": "preposition",
    "conj": "conjunction",
    "pron": "pronoun",
    "interj": "interjection",
}


def normalize_word(raw: str) -> str:
    return raw.strip().lower().strip(".,!?;:\"'()[]")


def _parse_datamuse_def(raw: str) -> tuple[str, str]:
    if "\t" in raw:
        pos, definition = raw.split("\t", 1)
        return _POS_MAP.get(pos.strip(), pos.strip()), definition.strip()
    return "", raw.strip()


def _lookup_free_dictionary(client: httpx.Client, word: str) -> Optional[WordDefinition]:
    try:
        res = client.get(_DICT_URL.format(word=word))
        if res.status_code == 404:
            return None
        res.raise_for_status()
        entries = res.json()
    except Exception as exc:
        _log.debug("free dictionary miss %s: %s", word, exc)
        return None

    if not entries:
        return None

    entry = entries[0]
    phonetic = entry.get("phonetic") or ""
    if not phonetic and entry.get("phonetics"):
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

    return WordDefinition(
        word=word,
        phonetic=phonetic,
        pos=pos,
        definition=definition,
        example=example,
        audio_url=audio_url,
    )


def _lookup_datamuse(client: httpx.Client, word: str) -> Optional[WordDefinition]:
    try:
        res = client.get(_DATAMUSE_URL, params={"sp": word, "md": "d", "max": 3})
        res.raise_for_status()
        rows = res.json()
    except Exception as exc:
        _log.debug("datamuse miss %s: %s", word, exc)
        return None

    for row in rows:
        if str(row.get("word", "")).lower() != word:
            continue
        defs = row.get("defs") or []
        if not defs:
            continue
        pos, definition = _parse_datamuse_def(defs[0])
        if definition:
            return WordDefinition(
                word=word,
                phonetic="",
                pos=pos,
                definition=definition,
                example="",
                audio_url=None,
            )
    return None


def _lookup_remote(word: str) -> Optional[WordDefinition]:
    """远程查词：Free Dictionary → Datamuse（专名/低频词）。"""
    variants = [word]
    titled = word[:1].upper() + word[1:] if word else word
    if titled != word:
        variants.append(titled)

    with httpx.Client(timeout=10.0) as client:
        for variant in variants:
            hit = _lookup_free_dictionary(client, variant)
            if hit:
                return hit.model_copy(update={"word": word})
            if variant != word:
                time.sleep(0.05)
        hit = _lookup_datamuse(client, word)
        if hit:
            return hit
    return None


def lookup_word(store, word: str) -> WordDefinition | None:
    """查词：本地缓存 → 多源远程（结果写回缓存）。"""
    w = normalize_word(word)
    if not w or not _WORD_RE.match(w):
        return None

    cached = store.get_word_cache(w)
    if cached and cached.get("definition"):
        return WordDefinition(**cached)

    result = _lookup_remote(w)
    if not result:
        return None

    store.save_word_cache(w, result.model_dump())
    return result


def definition_for_import(store, word: str) -> dict | None:
    """批量导入：能查到的直接缓存，查不到的占位（复习时再按需加载）。"""
    w = normalize_word(word)
    if not w or not _WORD_RE.match(w):
        return None

    hit = lookup_word(store, w)
    if hit:
        return hit.model_dump()

    return {
        "word": w,
        "definition": "",
        "pos": "",
        "phonetic": "",
        "example": "",
        "pending_lookup": True,
    }


def enrich_user_word_definition(store, word_id: str, word: str, definition: dict) -> dict:
    """按需补全生词释义并写回 user_words。"""
    if definition.get("definition") and not definition.get("pending_lookup"):
        return definition

    fresh = lookup_word(store, word)
    if fresh:
        payload = fresh.model_dump()
        payload.pop("pending_lookup", None)
        if hasattr(store, "update_user_word_definition"):
            store.update_user_word_definition(word_id, payload)
        return payload

    # 仍无结果：保留占位并标记，避免反复打外部 API
    fallback = {
        **definition,
        "word": normalize_word(word) or word,
        "definition": definition.get("definition")
        or f"{word}：公开词典暂未收录该词，可结合语境记忆或自行补充笔记。",
        "pending_lookup": False,
        "lookup_failed": True,
    }
    if hasattr(store, "update_user_word_definition"):
        store.update_user_word_definition(word_id, fallback)
    return fallback
