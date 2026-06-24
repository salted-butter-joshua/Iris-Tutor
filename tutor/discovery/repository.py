"""Discover 候选、投票与统计的数据访问。"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

DISCOVER_SCHEMA_SQLITE = """
CREATE TABLE IF NOT EXISTS discover_candidates (
  id TEXT PRIMARY KEY,
  concept_code TEXT NOT NULL,
  skill TEXT NOT NULL,
  difficulty REAL NOT NULL DEFAULT 0.5,
  title TEXT NOT NULL,
  summary TEXT,
  catalog_label TEXT,
  sample_item_id TEXT,
  stage TEXT NOT NULL DEFAULT 'published',
  created_by TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS discover_votes (
  user_id TEXT NOT NULL,
  candidate_id TEXT NOT NULL,
  vote INTEGER NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, candidate_id)
);
CREATE INDEX IF NOT EXISTS idx_discover_skill ON discover_candidates (skill, stage);
CREATE TABLE IF NOT EXISTS discover_weekly_rankings (
  id TEXT PRIMARY KEY,
  week_key TEXT NOT NULL,
  skill TEXT,
  difficulty_band TEXT,
  candidate_id TEXT NOT NULL,
  rank INTEGER NOT NULL,
  score REAL NOT NULL,
  computed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_disc_week ON discover_weekly_rankings (week_key, skill, difficulty_band);
"""

DISCOVER_SCHEMA_PG = """
CREATE TABLE IF NOT EXISTS discover_candidates (
  id TEXT PRIMARY KEY,
  concept_code TEXT NOT NULL,
  skill TEXT NOT NULL,
  difficulty REAL NOT NULL DEFAULT 0.5,
  title TEXT NOT NULL,
  summary TEXT,
  catalog_label TEXT,
  sample_item_id TEXT,
  stage TEXT NOT NULL DEFAULT 'published',
  created_by TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS discover_votes (
  user_id TEXT NOT NULL REFERENCES users(id),
  candidate_id TEXT NOT NULL REFERENCES discover_candidates(id),
  vote INTEGER NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, candidate_id)
);
CREATE INDEX IF NOT EXISTS idx_discover_skill ON discover_candidates (skill, stage);
CREATE TABLE IF NOT EXISTS discover_weekly_rankings (
  id TEXT PRIMARY KEY,
  week_key TEXT NOT NULL,
  skill TEXT,
  difficulty_band TEXT,
  candidate_id TEXT NOT NULL REFERENCES discover_candidates(id),
  rank INTEGER NOT NULL,
  score REAL NOT NULL,
  computed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_disc_week ON discover_weekly_rankings (week_key, skill, difficulty_band);
"""


def difficulty_band(d: float) -> str:
    if d < 0.35:
        return "beginner"
    if d < 0.65:
        return "intermediate"
    return "advanced"


def _uid() -> str:
    return uuid.uuid4().hex


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_schema(store: Any) -> None:
    if hasattr(store, "conn"):
        with store._lock:
            store.conn.executescript(DISCOVER_SCHEMA_SQLITE)
            store.conn.commit()
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(DISCOVER_SCHEMA_PG)


def find_by_concept_skill(store: Any, concept_code: str, skill: str) -> Optional[dict]:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                "SELECT * FROM discover_candidates WHERE concept_code = ? AND skill = ?",
                (concept_code, skill),
            ).fetchone()
            return dict(row) if row else None
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT * FROM discover_candidates WHERE concept_code = %s AND skill = %s",
            (concept_code, skill),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def upsert_candidate(
    store: Any,
    *,
    concept_code: str,
    skill: str,
    difficulty: float,
    title: str,
    summary: str = "",
    catalog_label: Optional[str] = None,
    sample_item_id: Optional[str] = None,
    stage: str = "published",
    created_by: Optional[str] = None,
) -> bool:
    """按 concept_code+skill 幂等写入；已存在则跳过。返回是否新插入。"""
    if find_by_concept_skill(store, concept_code, skill):
        return False
    cid = _uid()
    label = catalog_label or concept_code
    if hasattr(store, "conn"):
        with store._lock:
            store.conn.execute(
                """
                INSERT INTO discover_candidates(
                  id, concept_code, skill, difficulty, title, summary,
                  catalog_label, sample_item_id, stage, created_by, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    cid, concept_code, skill, difficulty, title, summary,
                    label, sample_item_id, stage, created_by, _now_iso(),
                ),
            )
            store.conn.commit()
        return True
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO discover_candidates(
              id, concept_code, skill, difficulty, title, summary,
              catalog_label, sample_item_id, stage, created_by, created_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
            """,
            (
                cid, concept_code, skill, difficulty, title, summary,
                label, sample_item_id, stage, created_by,
            ),
        )
    return True


def sync_from_items(store: Any, *, limit: int = 80) -> int:
    """从题库按 concept_code 聚合补充候选（幂等，不覆盖已有）。"""
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            rows = store.conn.execute(
                """
                SELECT i.concept_code, i.skill, AVG(i.difficulty) AS difficulty,
                       MIN(i.id) AS sample_item_id,
                       MIN(json_extract(i.payload, '$.stem')) AS stem
                FROM items i
                WHERE i.concept_code IS NOT NULL AND i.concept_code != ''
                GROUP BY i.concept_code, i.skill
                ORDER BY COUNT(*) DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            row_dicts = [dict(r) for r in rows]
        inserted = 0
        for row in row_dicts:
            if upsert_candidate(
                store,
                concept_code=row["concept_code"],
                skill=row["skill"],
                difficulty=float(row["difficulty"] or 0.5),
                title=(row["stem"] or row["concept_code"])[:80],
                summary=f"知识点 {row['concept_code']}",
                catalog_label=row["concept_code"],
                sample_item_id=row["sample_item_id"],
                stage="published",
            ):
                inserted += 1
        return inserted
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT i.concept_code, i.skill, AVG(i.difficulty) AS difficulty,
                   MIN(i.id) AS sample_item_id,
                   MIN(i.payload->>'stem') AS stem
            FROM items i
            WHERE i.concept_code IS NOT NULL AND i.concept_code != ''
            GROUP BY i.concept_code, i.skill
            ORDER BY COUNT(*) DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cur.fetchall()
        inserted = 0
        for row in rows:
            if upsert_candidate(
                store,
                concept_code=row["concept_code"],
                skill=row["skill"],
                difficulty=float(row["difficulty"] or 0.5),
                title=((row["stem"] or row["concept_code"]) or "")[:80],
                summary=f"知识点 {row['concept_code']}",
                catalog_label=row["concept_code"],
                sample_item_id=row["sample_item_id"],
                stage="published",
            ):
                inserted += 1
    return inserted


def seed_from_items(store: Any, *, limit: int = 40) -> int:
    """兼容旧调用：确保内置候选并同步题库。"""
    from .builtin import upsert_builtin_candidates

    upsert_builtin_candidates(store)
    return sync_from_items(store, limit=limit)


def _difficulty_bounds(band: Optional[str]) -> tuple[Optional[float], Optional[float]]:
    if not band or band == "all":
        return None, None
    if band == "beginner":
        return 0.0, 0.35
    if band == "intermediate":
        return 0.35, 0.65
    if band == "advanced":
        return 0.65, 1.01
    return None, None


def list_candidates(
    store: Any,
    *,
    skill: Optional[str] = None,
    difficulty: Optional[str] = None,
    stage: str = "published",
    offset: int = 0,
    limit: int = 20,
) -> list[dict]:
    ensure_schema(store)
    lo, hi = _difficulty_bounds(difficulty)
    conditions: list[str] = []
    params: list[Any] = []
    if stage != "all":
        conditions.append("c.stage = ?" if hasattr(store, "conn") else "c.stage = %s")
        params.append(stage)
    if skill:
        conditions.append("c.skill = ?" if hasattr(store, "conn") else "c.skill = %s")
        params.append(skill)
    if lo is not None:
        conditions.append("c.difficulty >= ?" if hasattr(store, "conn") else "c.difficulty >= %s")
        params.append(lo)
    if hi is not None:
        conditions.append("c.difficulty < ?" if hasattr(store, "conn") else "c.difficulty < %s")
        params.append(hi)
    where = " AND ".join(conditions) if conditions else "1=1"
    if hasattr(store, "conn"):
        sql = f"""
            SELECT c.*,
              COALESCE(SUM(CASE WHEN v.vote = 1 THEN 1 ELSE 0 END), 0) AS upvotes,
              COALESCE(SUM(CASE WHEN v.vote = -1 THEN 1 ELSE 0 END), 0) AS downvotes
            FROM discover_candidates c
            LEFT JOIN discover_votes v ON v.candidate_id = c.id
            WHERE {where}
            GROUP BY c.id
            ORDER BY c.created_at DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        with store._lock:
            rows = store.conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
    sql = f"""
        SELECT c.*,
          COALESCE(SUM(CASE WHEN v.vote = 1 THEN 1 ELSE 0 END), 0) AS upvotes,
          COALESCE(SUM(CASE WHEN v.vote = -1 THEN 1 ELSE 0 END), 0) AS downvotes
        FROM discover_candidates c
        LEFT JOIN discover_votes v ON v.candidate_id = c.id
        WHERE {where}
        GROUP BY c.id
        ORDER BY c.created_at DESC
        LIMIT %s OFFSET %s
    """
    params.extend([limit, offset])
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]


def get_candidates_by_ids(store: Any, candidate_ids: list[str]) -> list[dict]:
    if not candidate_ids:
        return []
    ensure_schema(store)
    placeholders = ",".join("?" if hasattr(store, "conn") else "%s" for _ in candidate_ids)
    sql = f"SELECT * FROM discover_candidates WHERE id IN ({placeholders})"
    if hasattr(store, "conn"):
        with store._lock:
            rows = store.conn.execute(sql, candidate_ids).fetchall()
            by_id = {r["id"]: dict(r) for r in rows}
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(sql, candidate_ids)
            rows = cur.fetchall()
            by_id = {r["id"]: dict(r) for r in rows}
    return [by_id[cid] for cid in candidate_ids if cid in by_id]


def list_stored_week_keys(store: Any, *, limit: int = 12) -> list[str]:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            rows = store.conn.execute(
                """
                SELECT DISTINCT week_key FROM discover_weekly_rankings
                ORDER BY week_key DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [r["week_key"] for r in rows]
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT week_key FROM discover_weekly_rankings
            ORDER BY week_key DESC LIMIT %s
            """,
            (limit,),
        )
        return [r["week_key"] for r in cur.fetchall()]


def get_candidate(store: Any, candidate_id: str) -> Optional[dict]:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                "SELECT * FROM discover_candidates WHERE id = ?", (candidate_id,)
            ).fetchone()
            return dict(row) if row else None
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM discover_candidates WHERE id = %s", (candidate_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def get_user_vote(store: Any, user_id: str, candidate_id: str) -> int:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                "SELECT vote FROM discover_votes WHERE user_id = ? AND candidate_id = ?",
                (user_id, candidate_id),
            ).fetchone()
            return int(row["vote"]) if row else 0
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT vote FROM discover_votes WHERE user_id = %s AND candidate_id = %s",
            (user_id, candidate_id),
        )
        row = cur.fetchone()
        return int(row["vote"]) if row else 0


def set_vote(store: Any, user_id: str, candidate_id: str, vote: int) -> bool:
    ensure_schema(store)
    if vote not in (-1, 0, 1):
        return False
    if not get_candidate(store, candidate_id):
        return False
    if hasattr(store, "conn"):
        with store._lock:
            if vote == 0:
                store.conn.execute(
                    "DELETE FROM discover_votes WHERE user_id = ? AND candidate_id = ?",
                    (user_id, candidate_id),
                )
            else:
                store.conn.execute(
                    """
                    INSERT INTO discover_votes(user_id, candidate_id, vote, updated_at)
                    VALUES (?,?,?,?)
                    ON CONFLICT(user_id, candidate_id) DO UPDATE SET
                      vote = excluded.vote, updated_at = excluded.updated_at
                    """,
                    (user_id, candidate_id, vote, _now_iso()),
                )
            store.conn.commit()
        return True
    with store._conn() as conn, conn.cursor() as cur:
        if vote == 0:
            cur.execute(
                "DELETE FROM discover_votes WHERE user_id = %s AND candidate_id = %s",
                (user_id, candidate_id),
            )
        else:
            cur.execute(
                """
                INSERT INTO discover_votes(user_id, candidate_id, vote, updated_at)
                VALUES (%s,%s,%s,NOW())
                ON CONFLICT(user_id, candidate_id) DO UPDATE SET
                  vote = EXCLUDED.vote, updated_at = NOW()
                """,
                (user_id, candidate_id, vote),
            )
    return True


def vote_totals(store: Any, candidate_id: str) -> tuple[int, int]:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                """
                SELECT
                  COALESCE(SUM(CASE WHEN vote = 1 THEN 1 ELSE 0 END), 0) AS upvotes,
                  COALESCE(SUM(CASE WHEN vote = -1 THEN 1 ELSE 0 END), 0) AS downvotes
                FROM discover_votes WHERE candidate_id = ?
                """,
                (candidate_id,),
            ).fetchone()
            return int(row["upvotes"]), int(row["downvotes"])
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
              COALESCE(SUM(CASE WHEN vote = 1 THEN 1 ELSE 0 END), 0) AS upvotes,
              COALESCE(SUM(CASE WHEN vote = -1 THEN 1 ELSE 0 END), 0) AS downvotes
            FROM discover_votes WHERE candidate_id = %s
            """,
            (candidate_id,),
        )
        row = cur.fetchone()
        return int(row["upvotes"]), int(row["downvotes"])


def concept_attempt_stats(store: Any, concept_code: str, skill: str) -> dict:
    """全站该知识点作答统计（7 日内均分 + 通关率）。"""
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                """
                SELECT
                  COUNT(*) AS attempts,
                  AVG(CASE WHEN a.is_correct = 1 THEN 1.0 ELSE 0.0 END) AS completion_rate,
                  AVG(CASE WHEN a.created_at >= ? THEN a.score END) AS avg_score_7d
                FROM attempts a
                INNER JOIN items i ON i.id = a.item_id
                WHERE i.concept_code = ? AND i.skill = ?
                """,
                (since, concept_code, skill),
            ).fetchone()
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  COUNT(*) AS attempts,
                  AVG(CASE WHEN a.is_correct = 1 THEN 1.0 ELSE 0.0 END) AS completion_rate,
                  AVG(CASE WHEN a.created_at >= %s THEN a.score END) AS avg_score_7d
                FROM attempts a
                INNER JOIN items i ON i.id = a.item_id
                WHERE i.concept_code = %s AND i.skill = %s
                """,
                (since, concept_code, skill),
            )
            row = cur.fetchone()
    attempts = int(row["attempts"] or 0)
    completion = float(row["completion_rate"] or 0.0)
    avg7 = row["avg_score_7d"]
    return {
        "attempts": attempts,
        "completion_rate": round(completion * 100, 1) if attempts else 0.0,
        "avg_score_7d": round(float(avg7), 1) if avg7 is not None else None,
    }


def insert_candidate(
    store: Any,
    *,
    user_id: str,
    concept_code: str,
    skill: str,
    difficulty: float,
    sample_item_id: Optional[str] = None,
    title: Optional[str] = None,
    summary: Optional[str] = None,
) -> tuple[Optional[str], Optional[str]]:
    ensure_schema(store)
    cid = _uid()
    display_title = title or concept_code
    display_summary = summary or f"用户提交 · {concept_code}"
    if hasattr(store, "conn"):
        with store._lock:
            dup = store.conn.execute(
                "SELECT id FROM discover_candidates WHERE concept_code = ? AND skill = ? AND stage != 'catalog'",
                (concept_code, skill),
            ).fetchone()
            if dup:
                return None, "该知识点已在 Discover 中"
            store.conn.execute(
                """
                INSERT INTO discover_candidates(
                  id, concept_code, skill, difficulty, title, summary,
                  catalog_label, sample_item_id, stage, created_by, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    cid, concept_code, skill, difficulty, display_title, display_summary,
                    concept_code, sample_item_id, "draft", user_id, _now_iso(),
                ),
            )
            if sample_item_id:
                store.conn.execute(
                    "UPDATE items SET source = 'discovered' WHERE id = ?",
                    (sample_item_id,),
                )
            store.conn.commit()
        return cid, None
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM discover_candidates WHERE concept_code = %s AND skill = %s AND stage != 'catalog'",
            (concept_code, skill),
        )
        if cur.fetchone():
            return None, "该知识点已在 Discover 中"
        cur.execute(
            """
            INSERT INTO discover_candidates(
              id, concept_code, skill, difficulty, title, summary,
              catalog_label, sample_item_id, stage, created_by, created_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
            """,
            (
                cid, concept_code, skill, difficulty, display_title, display_summary,
                concept_code, sample_item_id, "draft", user_id,
            ),
        )
        if sample_item_id:
            cur.execute(
                "UPDATE items SET source = 'discovered' WHERE id = %s",
                (sample_item_id,),
            )
    return cid, None


def has_weekly_rankings(store: Any, week_key: str) -> bool:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            row = store.conn.execute(
                "SELECT 1 FROM discover_weekly_rankings WHERE week_key = ? LIMIT 1",
                (week_key,),
            ).fetchone()
            return row is not None
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM discover_weekly_rankings WHERE week_key = %s LIMIT 1",
            (week_key,),
        )
        return cur.fetchone() is not None


def clear_weekly_rankings(store: Any, week_key: str) -> None:
    if hasattr(store, "conn"):
        with store._lock:
            store.conn.execute(
                "DELETE FROM discover_weekly_rankings WHERE week_key = ?",
                (week_key,),
            )
            store.conn.commit()
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM discover_weekly_rankings WHERE week_key = %s",
                (week_key,),
            )


def insert_weekly_ranking(
    store: Any,
    *,
    week_key: str,
    skill: Optional[str],
    difficulty_band: str,
    candidate_id: str,
    rank: int,
    score: float,
) -> None:
    rid = _uid()
    if hasattr(store, "conn"):
        with store._lock:
            store.conn.execute(
                """
                INSERT INTO discover_weekly_rankings(
                  id, week_key, skill, difficulty_band, candidate_id, rank, score, computed_at
                ) VALUES (?,?,?,?,?,?,?,?)
                """,
                (rid, week_key, skill, difficulty_band, candidate_id, rank, score, _now_iso()),
            )
            store.conn.commit()
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO discover_weekly_rankings(
                  id, week_key, skill, difficulty_band, candidate_id, rank, score, computed_at
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,NOW())
                """,
                (rid, week_key, skill, difficulty_band, candidate_id, rank, score),
            )


def list_weekly_ranked_candidate_ids(
    store: Any,
    *,
    week_key: str,
    skill: Optional[str],
    difficulty_band: Optional[str],
) -> list[str]:
    ensure_schema(store)
    conditions = ["week_key = ?" if hasattr(store, "conn") else "week_key = %s"]
    params: list[Any] = [week_key]
    if skill:
        conditions.append("skill = ?" if hasattr(store, "conn") else "skill = %s")
        params.append(skill)
    else:
        conditions.append("skill IS NULL")
    band = difficulty_band or "all"
    conditions.append(
        "difficulty_band = ?" if hasattr(store, "conn") else "difficulty_band = %s"
    )
    params.append(band)
    where = " AND ".join(conditions)
    sql = f"""
        SELECT candidate_id FROM discover_weekly_rankings
        WHERE {where}
        ORDER BY rank ASC
    """
    if hasattr(store, "conn"):
        with store._lock:
            rows = store.conn.execute(sql, params).fetchall()
            return [r["candidate_id"] for r in rows]
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return [r["candidate_id"] for r in cur.fetchall()]


def promote_candidate_to_catalog(store: Any, candidate_id: str) -> None:
    row = get_candidate(store, candidate_id)
    if not row:
        return
    sample_id = row.get("sample_item_id")
    if hasattr(store, "conn"):
        with store._lock:
            store.conn.execute(
                "UPDATE discover_candidates SET stage = 'catalog' WHERE id = ?",
                (candidate_id,),
            )
            if sample_id:
                store.conn.execute(
                    "UPDATE items SET source = 'catalog' WHERE id = ?",
                    (sample_id,),
                )
            elif row.get("concept_code"):
                store.conn.execute(
                    "UPDATE items SET source = 'catalog' WHERE concept_code = ? AND skill = ?",
                    (row["concept_code"], row["skill"]),
                )
            store.conn.commit()
    else:
        with store._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE discover_candidates SET stage = 'catalog' WHERE id = %s",
                (candidate_id,),
            )
            if sample_id:
                cur.execute(
                    "UPDATE items SET source = 'catalog' WHERE id = %s",
                    (sample_id,),
                )
            elif row.get("concept_code"):
                cur.execute(
                    "UPDATE items SET source = 'catalog' WHERE concept_code = %s AND skill = %s",
                    (row["concept_code"], row["skill"]),
                )


def list_mistake_hints(store: Any, user_id: str, *, limit: int = 12) -> list[dict]:
    ensure_schema(store)
    if hasattr(store, "conn"):
        with store._lock:
            rows = store.conn.execute(
                """
                SELECT concept_code, skill, error_type, COUNT(*) AS cnt,
                       MAX(explanation_zh) AS explanation_zh
                FROM errors
                WHERE user_id = ? AND concept_code IS NOT NULL AND concept_code != ''
                GROUP BY concept_code, skill, error_type
                ORDER BY cnt DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]
    with store._conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT concept_code, skill, error_type, COUNT(*) AS cnt,
                   MAX(explanation_zh) AS explanation_zh
            FROM errors
            WHERE user_id = %s AND concept_code IS NOT NULL AND concept_code != ''
            GROUP BY concept_code, skill, error_type
            ORDER BY cnt DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return [dict(r) for r in cur.fetchall()]


def load_sample_item(store: Any, item_id: Optional[str]) -> Optional[dict]:
    if not item_id:
        return None
    try:
        item = store.get_item(item_id)
    except Exception:
        return None
    payload = item.get("payload") or {}
    if isinstance(payload, str):
        payload = json.loads(payload)
    return {
        "stem": payload.get("stem") or payload.get("passage") or "",
        "options": payload.get("options") or [],
    }
