"""
Registry —— 题型插件注册表。把 Skill 映射到对应的 ActivityPlugin。
加新题型 = 写一个实现 interfaces.ActivityPlugin 的类,register 即用,核心不动。
"""
from __future__ import annotations

from ..contracts import Skill


class Registry:
    def __init__(self):
        self._plugins: dict[Skill, object] = {}

    def register(self, plugin) -> None:
        """plugin 需有 .skill (Skill) 属性。重复注册同一 skill 会覆盖。"""
        self._plugins[plugin.skill] = plugin

    def get(self, skill: Skill):
        if skill not in self._plugins:
            raise KeyError(f"no plugin registered for skill={skill}")
        return self._plugins[skill]

    def skills(self) -> list[Skill]:
        return list(self._plugins.keys())
