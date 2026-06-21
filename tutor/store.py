"""
SqliteStore —— 实现 interfaces.Store 的 v0 持久层。
v0 用 SQLite(一个文件);多人/上向量时换 Postgres,Store 接口不变。
所有方法都带 user_id 作用域。attempts 只追加。
"""
from __future__ import annotations
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from . import config


def _uid() -> str:
    return uuid.uuid4().hex


def _locked(fn):
    """串行化 SQLite 访问:多线程并发请求共享同一个 sqlite3 连接,必须互斥。"""
    import functools

    @functools.wraps(fn)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return fn(self, *args, **kwargs)

    return wrapper


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, handle TEXT UNIQUE NOT NULL,
  password_hash TEXT,
  level TEXT NOT NULL DEFAULT 'B1', goals TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY, skill TEXT NOT NULL, difficulty REAL NOT NULL DEFAULT 0.5,
  concept_code TEXT, source TEXT NOT NULL DEFAULT 'generated',
  payload TEXT NOT NULL, search_text TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, item_id TEXT, session_id TEXT,
  answer TEXT, is_correct INTEGER, score REAL, latency_ms INTEGER,
  affect_snapshot TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS errors (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, attempt_id TEXT, item_id TEXT,
  concept_code TEXT, skill TEXT NOT NULL, error_type TEXT,
  your_answer TEXT, correct_answer TEXT, explanation_zh TEXT,
  box INTEGER NOT NULL DEFAULT 1, review_count INTEGER NOT NULL DEFAULT 0,
  next_review TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS learner_ability (
  user_id TEXT NOT NULL, scope_type TEXT NOT NULL, scope_key TEXT NOT NULL,
  ability REAL NOT NULL DEFAULT 0.5, updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, scope_type, scope_key)
);
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, plan TEXT NOT NULL DEFAULT '[]',
  state TEXT NOT NULL DEFAULT '{}', affect TEXT,
  started_at TEXT NOT NULL, ended_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_errors_due ON errors (user_id, next_review);
CREATE INDEX IF NOT EXISTS idx_items_skill ON items (skill, difficulty);
"""


class SqliteStore:
    """
    SQLite 单文件持久层。FastAPI 同步路由跑在线程池里,会并发访问;
    SQLite 的 sqlite3 连接本身不是线程安全(check_same_thread=False 仅绕过断言),
    单写约束也需要串行化。这里用 RLock 包住每个方法,保证一次只有一个调用进 SQL。
    生产请走 PostgresStore(连接池版)。
    """

    def __init__(self, path: Optional[str] = None):
        self.conn = sqlite3.connect(path or config.DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self.conn.executescript(SCHEMA)
            self._migrate()
            self.conn.commit()

    def _migrate(self) -> None:
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(users)").fetchall()}
        if "password_hash" not in cols:
            self.conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")

    def close(self) -> None:
        with self._lock:
            try:
                self.conn.close()
            except Exception:
                pass

    # ---- 用户 ----
    @_locked
    def ensure_user(self, handle: str) -> str:
        row = self.conn.execute("SELECT id FROM users WHERE handle=?", (handle,)).fetchone()
        if row:
            return row["id"]
        uid = _uid()
        self.conn.execute(
            "INSERT INTO users(id,handle,password_hash,level,goals,created_at) VALUES(?,?,?,?,?,?)",
            (uid, handle, None, "B1", "{}", _now()))
        self.conn.commit()
        return uid

    @_locked
    def create_user(self, handle: str, password_hash: str) -> str:
        if self.conn.execute("SELECT 1 FROM users WHERE handle=?", (handle,)).fetchone():
            raise ValueError("handle_taken")
        uid = _uid()
        self.conn.execute(
            "INSERT INTO users(id,handle,password_hash,level,goals,created_at) VALUES(?,?,?,?,?,?)",
            (uid, handle, password_hash, "B1", "{}", _now()))
        self.conn.commit()
        return uid

    @_locked
    def get_user_by_handle(self, handle: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM users WHERE handle=?", (handle,)).fetchone()
        return dict(row) if row else None

    @_locked
    def get_user(self, user_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None

    # ---- 能力 ----
    @_locked
    def get_ability(self, user_id: str, scope_type: str, scope_key: str) -> float:
        row = self.conn.execute(
            "SELECT ability FROM learner_ability WHERE user_id=? AND scope_type=? AND scope_key=?",
            (user_id, scope_type, scope_key)).fetchone()
        return row["ability"] if row else 0.5

    @_locked
    def set_ability(self, user_id: str, scope_type: str, scope_key: str, ability: float) -> None:
        self.conn.execute(
            "INSERT INTO learner_ability(user_id,scope_type,scope_key,ability,updated_at) "
            "VALUES(?,?,?,?,?) ON CONFLICT(user_id,scope_type,scope_key) "
            "DO UPDATE SET ability=excluded.ability, updated_at=excluded.updated_at",
            (user_id, scope_type, scope_key, ability, _now()))
        self.conn.commit()

    # ---- 题库 ----
    @_locked
    def save_item(self, item: dict) -> str:
        iid = item.get("id") or _uid()
        self.conn.execute(
            "INSERT INTO items(id,skill,difficulty,concept_code,source,payload,search_text,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (iid, item["skill"], item.get("difficulty", 0.5), item.get("concept_code"),
             item.get("source", "generated"), json.dumps(item["payload"], ensure_ascii=False),
             item.get("search_text"), _now()))
        self.conn.commit()
        return iid

    @_locked
    def get_item(self, item_id: str) -> dict:
        row = self.conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
        d = dict(row)
        d["payload"] = json.loads(d["payload"])
        return d

    @_locked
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
        conditions = ["a.user_id = ?"]
        params: list[Any] = [user_id]
        if skill:
            conditions.append("i.skill = ?")
            params.append(skill)
        if concept_code:
            conditions.append("i.concept_code = ?")
            params.append(concept_code)
        if q:
            conditions.append("i.search_text LIKE ?")
            params.append(f"%{q}%")
        where = " AND ".join(conditions)
        count_row = self.conn.execute(
            f"SELECT COUNT(DISTINCT i.id) AS cnt FROM items i "
            f"INNER JOIN attempts a ON a.item_id = i.id WHERE {where}",
            params,
        ).fetchone()
        total = int(count_row["cnt"])
        rows = self.conn.execute(
            f"SELECT i.*, MAX(a.created_at) AS last_attempt_at FROM items i "
            f"INNER JOIN attempts a ON a.item_id = i.id WHERE {where} "
            f"GROUP BY i.id ORDER BY last_attempt_at DESC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()
        items = []
        for row in rows:
            d = dict(row)
            d["payload"] = json.loads(d["payload"])
            items.append(d)
        return items, total

    # ---- 作答日志(append only) ----
    @_locked
    def log_attempt(self, user_id: str, attempt: dict) -> str:
        aid = _uid()
        self.conn.execute(
            "INSERT INTO attempts(id,user_id,item_id,session_id,answer,is_correct,score,"
            "latency_ms,affect_snapshot,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (aid, user_id, attempt.get("item_id"), attempt.get("session_id"),
             json.dumps(attempt.get("answer"), ensure_ascii=False),
             attempt.get("is_correct"), attempt.get("score"), attempt.get("latency_ms"),
             json.dumps(attempt.get("affect_snapshot")) if attempt.get("affect_snapshot") else None,
             _now()))
        self.conn.commit()
        return aid

    @_locked
    def recent_attempts(self, user_id: str, n: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM attempts WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, n)).fetchall()
        return [dict(r) for r in rows]

    # ---- 错题 / SRS ----
    @_locked
    def upsert_error(self, user_id: str, error: dict) -> None:
        self.conn.execute(
            "INSERT INTO errors(id,user_id,attempt_id,item_id,concept_code,skill,error_type,"
            "your_answer,correct_answer,explanation_zh,box,review_count,next_review,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (error.get("id") or _uid(), user_id, error.get("attempt_id"), error.get("item_id"),
             error.get("concept_code"), error["skill"], error.get("error_type"),
             error.get("your_answer"), error.get("correct_answer"), error.get("explanation_zh"),
             error.get("box", 1), error.get("review_count", 0),
             error.get("next_review") or _now(), _now()))
        self.conn.commit()

    @_locked
    def due_errors(self, user_id: str, now: datetime, limit: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM errors WHERE user_id=? AND next_review<=? ORDER BY next_review LIMIT ?",
            (user_id, now.isoformat(), limit)).fetchall()
        return [dict(r) for r in rows]

    @_locked
    def update_error_schedule(self, error_id: str, box: int, next_review: datetime) -> None:
        self.conn.execute(
            "UPDATE errors SET box=?, review_count=review_count+1, next_review=? WHERE id=?",
            (box, next_review.isoformat(), error_id))
        self.conn.commit()

    @_locked
    def all_errors(self, user_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM errors WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]

    # ---- 会话 ----
    @_locked
    def save_session(self, user_id: str, session: dict) -> str:
        sid = session.get("id") or _uid()
        self.conn.execute(
            "INSERT INTO sessions(id,user_id,plan,state,affect,started_at) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan, state=excluded.state, affect=excluded.affect",
            (sid, user_id, json.dumps(session.get("plan", [])), json.dumps(session.get("state", {})),
             session.get("affect"), _now()))
        self.conn.commit()
        return sid

    @_locked
    def load_session(self, session_id: str) -> dict:
        row = self.conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        d = dict(row)
        d["plan"] = json.loads(d["plan"])
        d["state"] = json.loads(d["state"])
        return d
