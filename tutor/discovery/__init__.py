"""Discover 排名与详情服务。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from . import repository as repo
from .builtin import DISCOVER_SKILLS, upsert_builtin_candidates


def _week_key(dt: Optional[datetime] = None) -> str:
    d = dt or datetime.now(timezone.utc)
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def composite_score(
    upvotes: int,
    downvotes: int,
    completion_rate_pct: float,
    avg_score_7d: Optional[float],
) -> float:
    net = upvotes - downvotes
    vote_part = min(100.0, max(0.0, 50.0 + net * 4.0))
    completion_part = min(100.0, max(0.0, completion_rate_pct))
    score_part = (avg_score_7d if avg_score_7d is not None else 50.0)
    if score_part <= 1.0:
        score_part *= 100.0
    return round(0.35 * vote_part + 0.35 * completion_part + 0.30 * score_part, 1)


def ensure_discover_catalog(store: Any) -> None:
    upsert_builtin_candidates(store)
    repo.sync_from_items(store)


def _score_row(store: Any, row: dict) -> dict:
    stats = repo.concept_attempt_stats(store, row["concept_code"], row["skill"])
    up = int(row.get("upvotes") or 0)
    down = int(row.get("downvotes") or 0)
    if "upvotes" not in row:
        up, down = repo.vote_totals(store, row["id"])
    score = composite_score(up, down, stats["completion_rate"], stats["avg_score_7d"])
    return {**row, "score": score, "upvotes": up, "downvotes": down, **stats}


def compute_weekly_rankings(store: Any, week_key: str, *, force: bool = False) -> int:
    """计算并写入指定周的排名切片。返回写入条数。"""
    if not force and repo.has_weekly_rankings(store, week_key):
        return 0
    repo.clear_weekly_rankings(store, week_key)
    rows = repo.list_candidates(store, stage="published", limit=500)
    scored = [_score_row(store, r) for r in rows]
    scored.sort(key=lambda x: x["score"], reverse=True)
    written = 0

    def persist(slice_rows: list[dict], skill: Optional[str], band: str) -> None:
        nonlocal written
        for rank, item in enumerate(slice_rows, 1):
            repo.insert_weekly_ranking(
                store,
                week_key=week_key,
                skill=skill,
                difficulty_band=band,
                candidate_id=item["id"],
                rank=rank,
                score=float(item["score"]),
            )
            written += 1

    persist(scored, None, "all")
    for sk in DISCOVER_SKILLS:
        persist([x for x in scored if x["skill"] == sk], sk, "all")
    for band in ("beginner", "intermediate", "advanced"):
        persist(
            [x for x in scored if repo.difficulty_band(float(x.get("difficulty") or 0.5)) == band],
            None,
            band,
        )
    for sk in DISCOVER_SKILLS:
        for band in ("beginner", "intermediate", "advanced"):
            persist(
                [
                    x for x in scored
                    if x["skill"] == sk
                    and repo.difficulty_band(float(x.get("difficulty") or 0.5)) == band
                ],
                sk,
                band,
            )
    return written


def list_available_weeks(store: Any, *, limit: int = 12) -> list[dict]:
    """仅返回已有周榜数据的周次（无数据的不展示）。"""
    ensure_discover_catalog(store)
    current = _week_key()
    stored = repo.list_stored_week_keys(store, limit=limit)
    return [
        {
            "week_key": wk,
            "label": wk,
            "is_current": wk == current,
            "has_rankings": True,
        }
        for wk in stored
    ]


def _enrich_row(store: Any, row: dict, user_id: str) -> dict:
    stats = repo.concept_attempt_stats(store, row["concept_code"], row["skill"])
    up = int(row.get("upvotes") or 0)
    down = int(row.get("downvotes") or 0)
    if "upvotes" not in row:
        up, down = repo.vote_totals(store, row["id"])
    score = composite_score(up, down, stats["completion_rate"], stats["avg_score_7d"])
    my_vote = repo.get_user_vote(store, user_id, row["id"])
    return {
        "id": row["id"],
        "concept_code": row["concept_code"],
        "skill": row["skill"],
        "difficulty": float(row.get("difficulty") or 0.5),
        "title": row["title"],
        "summary": row.get("summary"),
        "catalog_label": row.get("catalog_label"),
        "stage": row.get("stage", "published"),
        "upvotes": up,
        "downvotes": down,
        "my_vote": my_vote,
        "score": score,
        "attempts": stats["attempts"],
        "completion_rate": stats["completion_rate"],
        "avg_score_7d": stats["avg_score_7d"],
    }


def _live_ranking_page(
    store: Any,
    user_id: str,
    *,
    skill: Optional[str],
    difficulty: Optional[str],
    stage: str,
    offset: int,
    page_size: int,
) -> tuple[list[dict], bool]:
    rows = repo.list_candidates(
        store,
        skill=skill,
        difficulty=difficulty,
        stage=stage,
        offset=0,
        limit=500,
    )
    enriched = [_enrich_row(store, r, user_id) for r in rows]
    enriched.sort(key=lambda x: x["score"], reverse=True)
    slice_ = enriched[offset : offset + page_size]
    return slice_, offset + page_size < len(enriched)


def get_ranking_page(
    store: Any,
    user_id: str,
    *,
    week_key: Optional[str] = None,
    skill: Optional[str] = None,
    difficulty: Optional[str] = None,
    stage: str = "published",
    page: int = 1,
    page_size: int = 20,
    refresh: bool = False,
) -> dict:
    ensure_discover_catalog(store)
    page = max(1, page)
    page_size = min(max(1, page_size), 50)
    offset = (page - 1) * page_size
    wk = week_key or _week_key()
    is_current = wk == _week_key()
    if is_current and (refresh or not repo.has_weekly_rankings(store, wk)):
        compute_weekly_rankings(store, wk, force=refresh)

    band = difficulty if difficulty and difficulty != "all" else "all"
    skill_filter = skill or None
    ids = repo.list_weekly_ranked_candidate_ids(
        store,
        week_key=wk,
        skill=skill_filter,
        difficulty_band=band,
    )

    if ids:
        page_ids = ids[offset : offset + page_size]
        rows = repo.get_candidates_by_ids(store, page_ids)
        rankings = [_enrich_row(store, r, user_id) for r in rows]
        has_more = offset + page_size < len(ids)
    elif is_current:
        rankings, has_more = _live_ranking_page(
            store,
            user_id,
            skill=skill,
            difficulty=difficulty,
            stage=stage,
            offset=offset,
            page_size=page_size,
        )
    else:
        rankings, has_more = [], False

    return {
        "rankings": rankings,
        "has_more": has_more,
        "week_label": wk,
        "stage": stage,
        "page": page,
        "page_size": page_size,
    }


def refresh_weekly_rankings(store: Any) -> dict:
    wk = _week_key()
    count = compute_weekly_rankings(store, wk, force=True)
    return {"week_key": wk, "entries_written": count, "ok": True}


def get_candidate_detail(store: Any, user_id: str, candidate_id: str) -> Optional[dict]:
    ensure_discover_catalog(store)
    row = repo.get_candidate(store, candidate_id)
    if not row:
        return None
    base = _enrich_row(store, row, user_id)
    sample = repo.load_sample_item(store, row.get("sample_item_id"))
    base["sample_item"] = sample
    base["recommended_item_id"] = row["concept_code"]
    if row.get("skill") == "vocab" and (row.get("catalog_label") or "").startswith("deck:"):
        base["deck_id"] = row["catalog_label"][5:]
    return base


def vote_discover_candidate(
    store: Any, user_id: str, candidate_id: str, vote: int
) -> tuple[bool, Optional[str]]:
    if vote not in (-1, 0, 1):
        return False, "vote must be -1, 0, or 1"
    ok = repo.set_vote(store, user_id, candidate_id, vote)
    if not ok:
        return False, "candidate not found"
    return True, None


def submit_discover_to_store(
    store: Any,
    *,
    user_id: str,
    concept_code: str,
    skill: str,
    difficulty: float,
) -> tuple[Optional[str], Optional[str]]:
    return repo.insert_candidate(
        store,
        user_id=user_id,
        concept_code=concept_code.strip(),
        skill=skill,
        difficulty=difficulty,
    )
