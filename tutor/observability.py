"""
可观测层 —— Langfuse 可选接入。未配置 key 时 no-op，不影响主链路。
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterator, Optional


def _enabled() -> bool:
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


@contextmanager
def trace_llm(name: str, *, metadata: Optional[dict] = None) -> Iterator[dict[str, Any]]:
    """包裹一次 LLM 调用。yield 的 dict 可写入 input/output。"""
    ctx: dict[str, Any] = {"name": name, "metadata": metadata or {}}
    if not _enabled():
        yield ctx
        return
    try:
        from langfuse.decorators import langfuse_context, observe

        @observe(name=name)
        def _inner():
            yield ctx

        with _inner() as c:
            yield c
    except Exception:
        yield ctx
