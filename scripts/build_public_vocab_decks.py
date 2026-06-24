#!/usr/bin/env python3
"""从开源词表生成公共词库 deck 文件（NGSL / AWL / NAWL / Google 10k）。"""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DATA = ROOT / "data" / "vocabulary"
OUT_PKG = ROOT / "tutor" / "vocab"
DECKS_DATA = OUT_DATA / "decks"
DECKS_PKG = OUT_PKG / "decks"

URLS = {
    "ngsl_stats": "https://raw.githubusercontent.com/FabriceBoyer/word_lists/main/ngsl/1.2/json/NGSL_1.2_stats.json",
    "google10k": "https://raw.githubusercontent.com/first20hours/google-10000-english/master/google-10000-english-no-swears.txt",
    "awl": "https://raw.githubusercontent.com/lpmi-13/machine_readable_wordlists/master/Academic/AWL/AWL.json",
    "nawl": "https://raw.githubusercontent.com/lpmi-13/machine_readable_wordlists/master/Academic/NAWL/NAWL.json",
}

TRAVEL_SEEDS = """
airport arrival baggage boarding booking border customs departure destination
direction flight gate hotel itinerary luggage map passport platform reservation
restaurant schedule souvenir station subway ticket tourism tourist transfer
vacation visa taxi luggage shuttle cruise ferry terminal platform embassy
""".split()

TECH_SEEDS = """
algorithm application artificial automation bandwidth browser cloud database digital
download feature framework hardware innovation interface internet network platform
privacy prototype release security software startup subscription upload version
wireless server mobile device code data email online password login cyber
""".split()

BUSINESS_SEEDS = """
agenda budget client colleague contract deadline delegate deliver department
employee employer executive expense forecast implement invoice negotiate partner
profit proposal quarter revenue schedule strategy supplier target approve annual
market sales marketing manager meeting report analysis investment finance account
""".split()


def fetch_json(url: str):
    with urllib.request.urlopen(url, timeout=60) as res:
        return json.loads(res.read().decode("utf-8"))


def fetch_lines(url: str) -> list[str]:
    with urllib.request.urlopen(url, timeout=60) as res:
        return [ln.strip().lower() for ln in res.read().decode("utf-8").splitlines() if ln.strip()]


def ngsl_by_rank() -> list[str]:
    rows = fetch_json(URLS["ngsl_stats"])
    rows.sort(key=lambda r: int(r["Rank"]))
    out: list[str] = []
    seen: set[str] = set()
    for row in rows:
        w = row["Lemma"].strip().lower()
        if w and w not in seen and re.match(r"^[a-z'-]+$", w):
            seen.add(w)
            out.append(w)
    return out


def awl_headwords() -> list[str]:
    data = fetch_json(URLS["awl"])
    out: list[str] = []
    seen: set[str] = set()
    for sub in data.values():
        if not isinstance(sub, dict):
            continue
        for head in sub:
            w = head.strip().lower()
            if w and w not in seen:
                seen.add(w)
                out.append(w)
    return sorted(out)


def nawl_words() -> list[str]:
    data = fetch_json(URLS["nawl"])
    out = sorted({w.strip().lower() for w in data if isinstance(w, str) and re.match(r"^[a-z'-]+$", w)})
    return out


def thematic_from_frequency(freq: list[str], seeds: list[str], *, limit: int) -> list[str]:
    seed_set = {s.lower() for s in seeds}
    picked: list[str] = []
    seen: set[str] = set()
    for w in freq:
        if w in seed_set and w not in seen:
            picked.append(w)
            seen.add(w)
    for w in freq:
        if len(picked) >= limit:
            break
        if w in seen:
            continue
        if any(s in w or w in s for s in seed_set):
            picked.append(w)
            seen.add(w)
    for w in seeds:
        if w not in seen and len(picked) < limit:
            picked.append(w)
            seen.add(w)
    return picked[:limit]


def write_words(path: Path, words: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(words) + "\n", encoding="utf-8")


def build_manifest(decks: list[dict]) -> dict:
    return {"decks": decks}


def main() -> None:
    print("Fetching open word lists...")
    ngsl = ngsl_by_rank()
    google = fetch_lines(URLS["google10k"])
    awl = awl_headwords()
    nawl = nawl_words()

    deck_specs: list[tuple[str, list[str], str, str, str]] = [
        (
            "daily_english",
            ngsl[:500],
            "日常高频 500 词",
            "NGSL 按词频前 500，日常交流必备",
            "A2",
        ),
        (
            "cet4_core",
            ngsl,
            "四级核心词汇",
            f"NGSL 1.2 全表 {len(ngsl)} 词，覆盖通用英语约 92%",
            "B1",
        ),
        (
            "cet6_core",
            google[2500:4000],
            "六级拓展词汇",
            "Google Books 词频第 2501–4000 词，适合六级与进阶阅读",
            "B2",
        ),
        (
            "ielts_academic",
            sorted(set(nawl) | set(awl)),
            "雅思学术词汇",
            f"NAWL + AWL 去重共 {len(set(nawl) | set(awl))} 词",
            "B2",
        ),
        (
            "academic",
            awl,
            "学术英语 AWL",
            f"Academic Word List 570 词族核心词",
            "B2",
        ),
        (
            "business",
            thematic_from_frequency(google, BUSINESS_SEEDS, limit=450),
            "商务英语词汇",
            "商务场景高频词（基于 Google 10k 筛选）",
            "B1",
        ),
        (
            "travel",
            thematic_from_frequency(google, TRAVEL_SEEDS, limit=280),
            "旅行英语词汇",
            "出行、住宿、机场场景常用词",
            "A2",
        ),
        (
            "tech_startup",
            thematic_from_frequency(google, TECH_SEEDS, limit=350),
            "科技与互联网词汇",
            "产品、互联网与科技语境常用词",
            "B1",
        ),
    ]

    manifest_decks: list[dict] = []
    for deck_id, words, title, desc, level in deck_specs:
        # 去重保序
        deduped: list[str] = []
        seen: set[str] = set()
        for w in words:
            w = w.strip().lower()
            if not w or w in seen:
                continue
            seen.add(w)
            deduped.append(w)

        rel = f"decks/{deck_id}.txt"
        write_words(DECKS_DATA / f"{deck_id}.txt", deduped)
        write_words(DECKS_PKG / f"{deck_id}.txt", deduped)
        manifest_decks.append({
            "id": deck_id,
            "title": title,
            "description": desc,
            "level": level,
            "words_file": rel,
            "word_count": len(deduped),
        })
        print(f"  {deck_id}: {len(deduped)} words")

    manifest = build_manifest(manifest_decks)
    (OUT_DATA / "public_decks.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT_PKG / "builtin_public_decks.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(manifest_decks)} decks to {DECKS_DATA} and {DECKS_PKG}")


if __name__ == "__main__":
    main()
