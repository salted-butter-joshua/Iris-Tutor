"""
EloAbilityModel —— 实现 interfaces.AbilityModel。
能力值 0–1 映射为出题难度；根据作答结果用 Elo 更新。
目标正确率由 config.TARGET_P 控制（默认 75%）。
"""
from __future__ import annotations

from . import config
from .contracts import Skill


class EloAbilityModel:
    """轻量 Elo：能力 ≈ 期望正确率，选题难度 ≈ 能力。"""

    K = 0.08  # 学习率

    def __init__(self, store):
        self.store = store

    def select_difficulty(self, user_id: str, skill: Skill) -> float:
        return self.store.get_ability(user_id, "skill", skill.value)

    def update(self, user_id: str, skill: Skill, item_difficulty: float, correct: bool) -> float:
        ability = self.store.get_ability(user_id, "skill", skill.value)
        expected = self._expected(ability, item_difficulty)
        actual = 1.0 if correct else 0.0
        delta = self.K * (actual - expected)
        new_ability = _clamp(ability + delta, 0.05, 0.95)
        self.store.set_ability(user_id, "skill", skill.value, new_ability)
        return new_ability

    @staticmethod
    def _expected(ability: float, difficulty: float) -> float:
        """能力高、难度低 → 期望正确率高。"""
        return 1.0 / (1.0 + 10 ** ((difficulty - ability) * 4))


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))
