"""LeitnerScheduler —— 实现 interfaces.Scheduler。纯函数式,无副作用。"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone

from . import config


class LeitnerScheduler:
    def __init__(self, box_days=None):
        self.box_days = box_days or config.BOX_DAYS  # [0,1,3,7,16]

    def on_review(self, box: int, remembered: bool) -> tuple[int, datetime]:
        new_box = min(box + 1, len(self.box_days)) if remembered else 1
        days = self.box_days[min(new_box - 1, len(self.box_days) - 1)]
        return new_box, datetime.now(timezone.utc) + timedelta(days=days)

    def is_due(self, next_review: datetime, now: datetime) -> bool:
        return next_review <= now

    def first_schedule(self) -> tuple[int, datetime]:
        """新错题入库:box=1,立即可复习。"""
        return 1, datetime.now(timezone.utc)
