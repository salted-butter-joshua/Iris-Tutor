"""Iris 英语老师 V0 —— 命令行自适应英语老师的最小可用骨架。"""
import sys as _sys

__version__ = "0.0.0"

# Windows 控制台默认 GBK,打印中文/emoji 会乱码或报错;统一切到 UTF-8。
for _stream in (_sys.stdout, _sys.stderr):
    _reconf = getattr(_stream, "reconfigure", None)
    if _reconf is not None:
        try:
            _reconf(encoding="utf-8")
        except Exception:
            pass
