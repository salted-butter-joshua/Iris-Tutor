"""根据环境变量选择 SqliteStore 或 PostgresStore。"""
from __future__ import annotations

import os
from typing import TYPE_CHECKING, Union

from . import config
from .store import SqliteStore
from .store_pg import PostgresStore

if TYPE_CHECKING:
    Store = Union[SqliteStore, PostgresStore]
else:
    Store = object

_store: SqliteStore | PostgresStore | None = None


def _database_url() -> str | None:
    return os.environ.get("DATABASE_URL") or os.environ.get("TUTOR_DATABASE_URL") or config.DATABASE_URL


def create_store() -> SqliteStore | PostgresStore:
    dsn = _database_url()
    if dsn:
        return PostgresStore(
            dsn, min_size=config.DB_POOL_MIN, max_size=config.DB_POOL_MAX,
        )
    return SqliteStore(config.DB_PATH)


def get_store_instance() -> SqliteStore | PostgresStore:
    global _store
    if _store is None:
        _store = create_store()
    return _store


def reset_store() -> None:
    """测试或热切换时清空单例。"""
    global _store
    if _store is not None and hasattr(_store, "close"):
        try:
            _store.close()  # type: ignore[union-attr]
        except Exception:
            pass
    _store = None


def store_backend() -> str:
    return "postgres" if _database_url() else "sqlite"
