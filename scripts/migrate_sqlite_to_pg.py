#!/usr/bin/env python3
"""将 SQLite tutor.db 数据迁移到 Postgres（需已设置 DATABASE_URL）。"""
from __future__ import annotations

import json
import os
import sys

from tutor.store import SqliteStore
from tutor.store_factory import create_store


def main() -> None:
    sqlite_path = os.environ.get("TUTOR_DB", "tutor.db")
    if not (os.environ.get("DATABASE_URL") or os.environ.get("TUTOR_DATABASE_URL")):
        print("请设置 DATABASE_URL", file=sys.stderr)
        sys.exit(1)
    if not os.path.isfile(sqlite_path):
        print(f"SQLite 文件不存在: {sqlite_path}", file=sys.stderr)
        sys.exit(1)

    src = SqliteStore(sqlite_path)
    dst = create_store()

    users = [dict(r) for r in src.conn.execute("SELECT * FROM users").fetchall()]
    for u in users:
        if dst.get_user(u["id"]):
            continue
        with dst.conn.cursor() as cur:
            from psycopg.types.json import Jsonb
            from datetime import datetime, timezone

            def ts(v):
                if isinstance(v, str):
                    return datetime.fromisoformat(v.replace("Z", "+00:00"))
                return v

            cur.execute(
                "INSERT INTO users(id,handle,password_hash,level,goals,created_at) VALUES(%s,%s,%s,%s,%s,%s)",
                (u["id"], u["handle"], u.get("password_hash"), u["level"],
                 Jsonb(json.loads(u["goals"]) if isinstance(u["goals"], str) else u["goals"]),
                 ts(u["created_at"])),
            )
        dst.conn.commit()
    print(f"users: {len(users)}")

    items = [dict(r) for r in src.conn.execute("SELECT * FROM items").fetchall()]
    for it in items:
        try:
            dst.save_item({
                "id": it["id"], "skill": it["skill"], "difficulty": it["difficulty"],
                "concept_code": it.get("concept_code"), "source": it.get("source", "generated"),
                "payload": json.loads(it["payload"]) if isinstance(it["payload"], str) else it["payload"],
                "search_text": it.get("search_text"),
            })
        except Exception:
            pass
    print(f"items: {len(items)}")

    print("迁移完成（users + items；其余表可按需扩展）")


if __name__ == "__main__":
    main()
