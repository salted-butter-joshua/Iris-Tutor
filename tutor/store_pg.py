"""
PostgresStore —— 实现 interfaces.Store,与 SqliteStore 方法签名一致。
Docker / 生产环境通过 DATABASE_URL 启用。

并发模型:**连接池**(psycopg_pool.ConnectionPool)。
- FastAPI 同步路由跑在线程池里,会并发命中本 store;
- psycopg3 单连接不允许并发操作,必须每次从池里借一条连接、用完归还;
- `with self.pool.connection() as conn:` 退出时:成功则 commit,异常则 rollback;
  无需手动 conn.commit()/rollback()。
"""
from __future__ import annotations

import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "scripts" / "init_postgres.sql"


def _uid() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _j(v: Any) -> Jsonb | None:
    return Jsonb(v) if v is not None else None


class PostgresStore:
    def __init__(self, dsn: str, *, min_size: int = 1, max_size: int = 10):
        # row_factory 在 connect 期通过 kwargs 注入,池里借出的每条连接都自带 dict_row。
        self.pool = ConnectionPool(
            conninfo=dsn,
            min_size=min_size,
            max_size=max_size,
            kwargs={"row_factory": dict_row},
            open=True,
        )
        self._init_schema()

    @contextmanager
    def _conn(self):
        """从池里借一条连接;退出时 commit/rollback 自动处理。"""
        with self.pool.connection() as conn:
            yield conn

    def _init_schema(self) -> None:
        sql = _SCHEMA_PATH.read_text(encoding="utf-8")
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(sql)

    def close(self) -> None:
        try:
            self.pool.close()
        except Exception:
            pass

    # ---- 用户 ----
    def ensure_user(self, handle: str) -> str:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE handle=%s", (handle,))
            row = cur.fetchone()
            if row:
                return row["id"]
            uid = _uid()
            cur.execute(
                "INSERT INTO users(id,handle,password_hash,level,goals,created_at) "
                "VALUES(%s,%s,%s,%s,%s,%s)",
                (uid, handle, None, "B1", Jsonb({}), _now()),
            )
            return uid

    def create_user(self, handle: str, password_hash: str) -> str:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE handle=%s", (handle,))
            if cur.fetchone():
                raise ValueError("handle_taken")
            uid = _uid()
            cur.execute(
                "INSERT INTO users(id,handle,password_hash,level,goals,created_at) "
                "VALUES(%s,%s,%s,%s,%s,%s)",
                (uid, handle, password_hash, "B1", Jsonb({}), _now()),
            )
            return uid

    def get_user_by_handle(self, handle: str) -> Optional[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE handle=%s", (handle,))
            row = cur.fetchone()
        return dict(row) if row else None

    def get_user(self, user_id: str) -> Optional[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            row = cur.fetchone()
        return dict(row) if row else None

    # ---- 能力 ----
    def get_ability(self, user_id: str, scope_type: str, scope_key: str) -> float:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT ability FROM learner_ability WHERE user_id=%s AND scope_type=%s AND scope_key=%s",
                (user_id, scope_type, scope_key),
            )
            row = cur.fetchone()
        return float(row["ability"]) if row else 0.5

    def set_ability(self, user_id: str, scope_type: str, scope_key: str, ability: float) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO learner_ability(user_id,scope_type,scope_key,ability,updated_at) "
                "VALUES(%s,%s,%s,%s,%s) ON CONFLICT(user_id,scope_type,scope_key) "
                "DO UPDATE SET ability=EXCLUDED.ability, updated_at=EXCLUDED.updated_at",
                (user_id, scope_type, scope_key, ability, _now()),
            )

    # ---- 题库 ----
    def save_item(self, item: dict) -> str:
        iid = item.get("id") or _uid()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO items(id,skill,difficulty,concept_code,source,payload,search_text,created_at) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    iid, item["skill"], item.get("difficulty", 0.5), item.get("concept_code"),
                    item.get("source", "generated"), Jsonb(item["payload"]),
                    item.get("search_text"), _now(),
                ),
            )
        return iid

    def get_item(self, item_id: str) -> dict:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM items WHERE id=%s", (item_id,))
            row = cur.fetchone()
        d = dict(row)
        if isinstance(d.get("payload"), str):
            d["payload"] = json.loads(d["payload"])
        return d

    def list_items(
        self,
        user_id: str,
        *,
        skill: Optional[str] = None,
        concept_code: Optional[str] = None,
        q: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict], int]:
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        offset = (page - 1) * page_size
        conditions = ["a.user_id = %s"]
        params: list[Any] = [user_id]
        if skill:
            conditions.append("i.skill = %s")
            params.append(skill)
        if concept_code:
            conditions.append("i.concept_code = %s")
            params.append(concept_code)
        if q:
            conditions.append("i.search_text ILIKE %s")
            params.append(f"%{q}%")
        where = " AND ".join(conditions)
        count_sql = (
            f"SELECT COUNT(DISTINCT i.id) AS cnt FROM items i "
            f"INNER JOIN attempts a ON a.item_id = i.id WHERE {where}"
        )
        list_sql = (
            f"SELECT i.*, MAX(a.created_at) AS last_attempt_at FROM items i "
            f"INNER JOIN attempts a ON a.item_id = i.id WHERE {where} "
            f"GROUP BY i.id ORDER BY last_attempt_at DESC LIMIT %s OFFSET %s"
        )
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(count_sql, params)
            total = int(cur.fetchone()["cnt"])
            cur.execute(list_sql, params + [page_size, offset])
            rows = cur.fetchall()
        items = []
        for row in rows:
            d = dict(row)
            if isinstance(d.get("payload"), str):
                d["payload"] = json.loads(d["payload"])
            items.append(d)
        return items, total

    # ---- 作答日志(append only) ----
    def log_attempt(self, user_id: str, attempt: dict) -> str:
        aid = _uid()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO attempts(id,user_id,item_id,session_id,answer,is_correct,score,"
                "latency_ms,affect_snapshot,feedback,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    aid, user_id, attempt.get("item_id"), attempt.get("session_id"),
                    _j(attempt.get("answer")),
                    attempt.get("is_correct"), attempt.get("score"), attempt.get("latency_ms"),
                    _j(attempt.get("affect_snapshot")), _j(attempt.get("feedback")), _now(),
                ),
            )
        return aid

    def recent_attempts(self, user_id: str, n: int) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM attempts WHERE user_id=%s ORDER BY created_at DESC LIMIT %s",
                (user_id, n),
            )
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    # ---- 错题 / SRS ----
    def upsert_error(self, user_id: str, error: dict) -> None:
        nxt = error.get("next_review")
        if isinstance(nxt, str):
            nxt_dt = datetime.fromisoformat(nxt.replace("Z", "+00:00"))
        elif isinstance(nxt, datetime):
            nxt_dt = nxt
        else:
            nxt_dt = _now()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO errors(id,user_id,attempt_id,item_id,concept_code,skill,error_type,"
                "your_answer,correct_answer,explanation_zh,box,review_count,next_review,created_at) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    error.get("id") or _uid(), user_id, error.get("attempt_id"), error.get("item_id"),
                    error.get("concept_code"), error["skill"], error.get("error_type"),
                    error.get("your_answer"), error.get("correct_answer"), error.get("explanation_zh"),
                    error.get("box", 1), error.get("review_count", 0), nxt_dt, _now(),
                ),
            )

    def due_errors(self, user_id: str, now: datetime, limit: int) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM errors WHERE user_id=%s AND next_review<=%s ORDER BY next_review LIMIT %s",
                (user_id, now, limit),
            )
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    def update_error_schedule(self, error_id: str, box: int, next_review: datetime) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE errors SET box=%s, review_count=review_count+1, next_review=%s WHERE id=%s",
                (box, next_review, error_id),
            )

    def all_errors(self, user_id: str) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM errors WHERE user_id=%s ORDER BY created_at DESC", (user_id,),
            )
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    # ---- 会话 ----
    def save_session(self, user_id: str, session: dict) -> str:
        sid = session.get("id") or _uid()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO sessions(id,user_id,plan,state,affect,started_at) VALUES(%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(id) DO UPDATE SET plan=EXCLUDED.plan, state=EXCLUDED.state, affect=EXCLUDED.affect",
                (
                    sid, user_id, Jsonb(session.get("plan", [])), Jsonb(session.get("state", {})),
                    session.get("affect"), _now(),
                ),
            )
        return sid

    def load_session(self, session_id: str) -> dict:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM sessions WHERE id=%s", (session_id,))
            row = cur.fetchone()
        d = dict(row)
        for key in ("plan", "state"):
            if isinstance(d.get(key), str):
                d[key] = json.loads(d[key])
        return d

    # ---- 写作档案 ----
    def writing_attempt_stats(self, user_id: str) -> dict:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS cnt, AVG(a.score) AS avg_score "
                "FROM attempts a JOIN items i ON a.item_id = i.id "
                "WHERE a.user_id = %s AND i.skill = 'writing' AND a.score IS NOT NULL",
                (user_id,),
            )
            row = cur.fetchone()
        cnt = int(row["cnt"] or 0)
        avg = float(row["avg_score"] or 0.0)
        return {"count": cnt, "avg_score": round(avg * 100, 1) if cnt else 0.0}

    def list_writing_attempts(
        self, user_id: str, *, page: int = 1, page_size: int = 20,
    ) -> tuple[list[dict], int]:
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        offset = (page - 1) * page_size
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM attempts a JOIN items i ON a.item_id = i.id "
                "WHERE a.user_id = %s AND i.skill = 'writing'",
                (user_id,),
            )
            total = int(cur.fetchone()["cnt"])
            cur.execute(
                "SELECT a.*, i.payload AS item_payload, i.concept_code "
                "FROM attempts a JOIN items i ON a.item_id = i.id "
                "WHERE a.user_id = %s AND i.skill = 'writing' "
                "ORDER BY a.created_at DESC LIMIT %s OFFSET %s",
                (user_id, page_size, offset),
            )
            rows = cur.fetchall()
        out = []
        for row in rows:
            d = dict(row)
            payload = d.pop("item_payload", {})
            if isinstance(payload, str):
                payload = json.loads(payload)
            d["item_payload"] = payload
            if isinstance(d.get("answer"), str):
                try:
                    d["answer"] = json.loads(d["answer"])
                except json.JSONDecodeError:
                    pass
            fb = d.get("feedback")
            if isinstance(fb, str):
                try:
                    d["feedback"] = json.loads(fb)
                except json.JSONDecodeError:
                    pass
            out.append(d)
        return out, total

    # ---- 词汇 / 生词本 ----
    def get_word_cache(self, word: str) -> Optional[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT data FROM word_cache WHERE word=%s", (word.lower(),))
            row = cur.fetchone()
        return dict(row["data"]) if row else None

    def save_word_cache(self, word: str, data: dict) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO word_cache(word, data, updated_at) VALUES(%s,%s,%s) "
                "ON CONFLICT(word) DO UPDATE SET data=EXCLUDED.data, updated_at=EXCLUDED.updated_at",
                (word.lower(), Jsonb(data), _now()),
            )

    def add_user_word(self, user_id: str, word: dict) -> str:
        wid = word.get("id") or _uid()
        nxt = word.get("next_review")
        if isinstance(nxt, str):
            nxt_dt = datetime.fromisoformat(nxt.replace("Z", "+00:00"))
        elif isinstance(nxt, datetime):
            nxt_dt = nxt
        else:
            nxt_dt = _now()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO user_words(id,user_id,word,definition,source,context,box,"
                "review_count,next_review,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(user_id, word) DO UPDATE SET "
                "definition=EXCLUDED.definition, source=EXCLUDED.source, context=EXCLUDED.context",
                (
                    wid, user_id, word["word"].lower(), Jsonb(word["definition"]),
                    word.get("source"), word.get("context"), word.get("box", 1),
                    word.get("review_count", 0), nxt_dt, _now(),
                ),
            )
        return wid

    def add_user_words_batch(self, user_id: str, words: list[dict]) -> int:
        n = 0
        with self._conn() as conn, conn.cursor() as cur:
            for word in words:
                wid = word.get("id") or _uid()
                nxt = word.get("next_review")
                if isinstance(nxt, str):
                    nxt_dt = datetime.fromisoformat(nxt.replace("Z", "+00:00"))
                elif isinstance(nxt, datetime):
                    nxt_dt = nxt
                else:
                    nxt_dt = _now()
                cur.execute(
                    "INSERT INTO user_words(id,user_id,word,definition,source,context,box,"
                    "review_count,next_review,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                    "ON CONFLICT(user_id, word) DO UPDATE SET "
                    "definition=EXCLUDED.definition, source=EXCLUDED.source, context=EXCLUDED.context",
                    (
                        wid, user_id, word["word"].lower(), Jsonb(word["definition"]),
                        word.get("source"), word.get("context"), word.get("box", 1),
                        word.get("review_count", 0), nxt_dt, _now(),
                    ),
                )
                n += 1
        return n

    def update_user_word_definition(self, word_id: str, definition: dict) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE user_words SET definition=%s WHERE id=%s",
                (Jsonb(definition), word_id),
            )

    def get_user_word(self, user_id: str, word_id: str) -> Optional[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM user_words WHERE user_id=%s AND id=%s",
                (user_id, word_id),
            )
            row = cur.fetchone()
        return dict(row) if row else None

    def list_user_words(
        self,
        user_id: str,
        *,
        limit: int = 200,
        offset: int = 0,
        source_prefix: str | None = None,
    ) -> list[dict]:
        conditions = ["user_id=%s"]
        params: list = [user_id]
        if source_prefix:
            conditions.append("source LIKE %s")
            params.append(f"{source_prefix}%")
        where = " AND ".join(conditions)
        params.extend([limit, offset])
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT * FROM user_words WHERE {where} ORDER BY created_at DESC LIMIT %s OFFSET %s",
                params,
            )
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    def count_user_words(self, user_id: str, *, source_prefix: str | None = None) -> int:
        conditions = ["user_id=%s"]
        params: list = [user_id]
        if source_prefix:
            conditions.append("source LIKE %s")
            params.append(f"{source_prefix}%")
        where = " AND ".join(conditions)
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT COUNT(*) AS cnt FROM user_words WHERE {where}",
                params,
            )
            row = cur.fetchone()
        return int(row["cnt"])

    def due_user_words(self, user_id: str, now: datetime, limit: int) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM user_words WHERE user_id=%s AND next_review<=%s "
                "ORDER BY next_review LIMIT %s",
                (user_id, now, limit),
            )
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    def update_user_word_schedule(self, word_id: str, box: int, next_review: datetime) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE user_words SET box=%s, review_count=review_count+1, next_review=%s WHERE id=%s",
                (box, next_review, word_id),
            )

    def delete_user_word(self, user_id: str, word_id: str) -> bool:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM user_words WHERE id=%s AND user_id=%s RETURNING id",
                (word_id, user_id),
            )
            row = cur.fetchone()
        return row is not None

    def vocab_stats(self, user_id: str) -> dict:
        now = _now()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM user_words WHERE user_id=%s", (user_id,))
            total = int(cur.fetchone()["cnt"])
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM user_words WHERE user_id=%s AND next_review<=%s",
                (user_id, now),
            )
            due = int(cur.fetchone()["cnt"])
        return {"total": total, "due": due}

    # ---- 语音评分缓存 ----
    def get_speech_cache(self, key: str) -> Optional[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT data FROM speech_cache WHERE cache_key=%s", (key,))
            row = cur.fetchone()
        return dict(row["data"]) if row else None

    def save_speech_cache(self, key: str, data: dict) -> None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO speech_cache(cache_key, data, updated_at) VALUES(%s,%s,%s) "
                "ON CONFLICT(cache_key) DO UPDATE SET data=EXCLUDED.data, updated_at=EXCLUDED.updated_at",
                (key, Jsonb(data), _now()),
            )

    # ---- 听力语料库 ----
    def list_listening_corpus(self, user_id: str | None = None) -> list[dict]:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM listening_corpus ORDER BY created_at DESC")
            rows = cur.fetchall()
        return [dict(r) for r in rows]

    def get_listening_corpus(self, corpus_id: str) -> dict | None:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM listening_corpus WHERE id=%s", (corpus_id,))
            row = cur.fetchone()
        return dict(row) if row else None

    def save_listening_corpus(self, row: dict) -> str:
        cid = row.get("id") or _uid()
        now = _now()
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO listening_corpus("
                "id,owner_id,title,source,source_label,difficulty,transcript,"
                "audio_url,external_url,subtitle_cues,questions,created_at,updated_at"
                ") VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(id) DO UPDATE SET "
                "title=EXCLUDED.title, source=EXCLUDED.source, source_label=EXCLUDED.source_label, "
                "difficulty=EXCLUDED.difficulty, transcript=EXCLUDED.transcript, "
                "audio_url=EXCLUDED.audio_url, external_url=EXCLUDED.external_url, "
                "subtitle_cues=EXCLUDED.subtitle_cues, questions=EXCLUDED.questions, "
                "updated_at=EXCLUDED.updated_at",
                (
                    cid, row["owner_id"], row["title"], row.get("source", "custom"),
                    row.get("source_label", "我的语料"), float(row.get("difficulty", 0.5)),
                    row["transcript"], row.get("audio_url"), row.get("external_url"),
                    Jsonb(row.get("subtitle_cues") or []),
                    Jsonb(row.get("questions") or []),
                    now, now,
                ),
            )
        return cid

    def delete_listening_corpus(self, corpus_id: str, user_id: str) -> bool:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM listening_corpus WHERE id=%s AND owner_id=%s RETURNING id",
                (corpus_id, user_id),
            )
            row = cur.fetchone()
        return row is not None

    def update_listening_corpus_audio(self, corpus_id: str, user_id: str, audio_url: str) -> bool:
        with self._conn() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE listening_corpus SET audio_url=%s, updated_at=%s "
                "WHERE id=%s AND owner_id=%s RETURNING id",
                (audio_url, _now(), corpus_id, user_id),
            )
            row = cur.fetchone()
        return row is not None
