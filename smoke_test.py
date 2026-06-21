"""冒烟测试:不需要 API key。用 mock LLM 验证 出题→判分→错题→复习→统计 全链路。"""
import os, tempfile
os.environ["TUTOR_DB"] = os.path.join(tempfile.mkdtemp(), "smoke.db")

from tutor.store import SqliteStore
from tutor.scheduler import LeitnerScheduler
from tutor.plugins.grammar import GrammarPlugin
from tutor.contracts import Skill
from tutor import engine


class MockLLM:
    """假装是模型,返回两道固定语法题。"""
    def complete(self, *, system, messages, schema=None):
        return {"items": [
            {"stem": "She ___ to London last year.", "options": ["go", "goes", "went", "gone"],
             "answer": 2, "explanation_zh": "last year 是过去时间,用过去式 went。", "concept_code": "grammar.tense"},
            {"stem": "I'm interested ___ music.", "options": ["on", "in", "at", "for"],
             "answer": 1, "explanation_zh": "be interested in 是固定搭配。", "concept_code": "grammar.preposition"},
        ]}


def main():
    store = SqliteStore()
    sched = LeitnerScheduler()
    plugin = GrammarPlugin(MockLLM())
    uid = store.ensure_user("tester")

    # 1) 出题 + 存库
    qs = engine.generate_practice(store, plugin, skill=Skill.grammar, difficulty=0.5, n=2)
    assert len(qs) == 2, "应出 2 题"
    assert qs[0]["item_id"], "题目应入库拿到 id"
    print("1. 出题+存库 OK,题1:", qs[0]["payload"]["stem"])

    # 2) 第1题答对、第2题答错
    r1 = engine.submit_answer(store, plugin, sched, user_id=uid,
                              item_id=qs[0]["item_id"], payload=qs[0]["payload"], user_answer=2)
    r2 = engine.submit_answer(store, plugin, sched, user_id=uid,
                              item_id=qs[1]["item_id"], payload=qs[1]["payload"], user_answer=0)
    assert r1["is_correct"] is True and r2["is_correct"] is False
    print("2. 判分 OK:", r1["comment_zh"], "/", r2["errors"][0]["note_zh"])

    # 3) 错题进了错题本且到期可复习
    due = engine.get_due_reviews(store, user_id=uid)
    assert len(due) == 1, f"应有 1 个到期错题,实际 {len(due)}"
    print("3. 错题本 OK,待复习:", due[0]["correct_answer"])

    # 4) 复习"记住了"→ 盒子升级、下次复习推后
    err = due[0]
    engine.apply_review(store, sched, error_id=err["id"], box=err["box"], remembered=True)
    due_after = engine.get_due_reviews(store, user_id=uid)
    assert len(due_after) == 0, "记住后应不再到期"
    print("4. SRS 调度 OK:复习后不再到期")

    # 5) 统计
    s = engine.stats(store, user_id=uid)
    assert s["answered"] == 2 and s["accuracy"] == 50 and s["errors_total"] == 1
    print("5. 统计 OK:", s)
    print("\n✅ 全链路通过 —— 确定性主链路无需 API key 即可运行")


if __name__ == "__main__":
    main()
