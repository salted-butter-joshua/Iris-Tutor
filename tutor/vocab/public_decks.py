"""公共词汇词库 —— 内置 JSON 清单 + 外部词表文件，支持一键导入生词本。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

_PKG_MANIFEST = Path(__file__).resolve().parent / "builtin_public_decks.json"
_PKG_DECKS_DIR = Path(__file__).resolve().parent / "decks"
_DATA_MANIFEST = Path(__file__).resolve().parents[2] / "data" / "vocabulary" / "public_decks.json"
_DATA_DECKS_DIR = Path(__file__).resolve().parents[2] / "data" / "vocabulary" / "decks"


def _read_words_file(base_dir: Path, rel: str) -> list[str]:
    path = base_dir / rel
    if not path.is_file():
        # 兼容 words_file 仅文件名
        alt = base_dir / Path(rel).name
        path = alt if alt.is_file() else path
    if not path.is_file():
        return []
    words: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        w = line.strip().lower()
        if w and not w.startswith("#"):
            words.append(w)
    return words


def _resolve_words(deck: dict, base_dir: Path) -> list[str]:
    if deck.get("words_file"):
        loaded = _read_words_file(base_dir, deck["words_file"])
        if loaded:
            return loaded
    inline = deck.get("words") or []
    return [str(w).strip().lower() for w in inline if str(w).strip()]


def _load_manifest_pairs() -> list[tuple[dict, Path]]:
    pairs: list[tuple[dict, Path]] = []
    if _PKG_MANIFEST.is_file():
        data = json.loads(_PKG_MANIFEST.read_text(encoding="utf-8"))
        for d in data.get("decks") or []:
            if d.get("id"):
                pairs.append((d, _PKG_DECKS_DIR.parent))
    if _DATA_MANIFEST.is_file():
        data = json.loads(_DATA_MANIFEST.read_text(encoding="utf-8"))
        for d in data.get("decks") or []:
            if d.get("id"):
                pairs.append((d, _DATA_DECKS_DIR.parent))
    return pairs


def _merged_decks() -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    for deck, base in _load_manifest_pairs():
        deck_id = deck["id"]
        words = _resolve_words(deck, base if deck.get("words_file") else Path("."))
        if not words and deck_id in by_id:
            continue
        merged = {**deck, "words": words}
        merged["word_count"] = len(words)
        by_id[deck_id] = merged
    return by_id


def list_decks() -> list[dict]:
    out = []
    for d in _merged_decks().values():
        out.append({
            "id": d["id"],
            "title": d["title"],
            "description": d.get("description", ""),
            "level": d.get("level", ""),
            "word_count": int(d.get("word_count") or len(d.get("words") or [])),
        })
    out.sort(key=lambda x: x["title"])
    return out


def get_deck(deck_id: str) -> Optional[dict]:
    d = _merged_decks().get(deck_id)
    if not d:
        return None
    words = list(d.get("words") or [])
    return {
        "id": d["id"],
        "title": d["title"],
        "description": d.get("description", ""),
        "level": d.get("level", ""),
        "words": words,
        "word_count": len(words),
    }
