"""
CLI 入口。运行:
  export MINIMAX_API_KEY=...           # PowerShell: $env:MINIMAX_API_KEY="..."
  python -m tutor.cli practice --n 5
  python -m tutor.cli review
  python -m tutor.cli chat
  python -m tutor.cli stats
"""
from __future__ import annotations
import argparse

from .contracts import Skill, TeacherTurnRequest
from .config import DEFAULT_USER, TARGET_P
from .store import SqliteStore
from .scheduler import LeitnerScheduler
from .llm import MiniMaxLLM
from .plugins.grammar import GrammarPlugin
from .plugins.registry import Registry
from .teacher import Teacher
from . import engine


def _bootstrap():
    store = SqliteStore()
    scheduler = LeitnerScheduler()
    llm = MiniMaxLLM()
    reg = Registry()
    reg.register(GrammarPlugin(llm))
    user_id = store.ensure_user(DEFAULT_USER)
    return store, scheduler, llm, reg, user_id


def cmd_practice(args):
    store, scheduler, llm, reg, user_id = _bootstrap()
    plugin = reg.get(Skill.grammar)
    # v0 还没接自适应,难度先用能力值(默认 0.5);v1 由 AbilityModel 决定
    difficulty = store.get_ability(user_id, "skill", "grammar")
    print(f"\n出 {args.n} 道语法题(难度 {difficulty:.2f})…\n")
    qs = engine.generate_practice(store, plugin, skill=Skill.grammar, difficulty=difficulty, n=args.n)
    for idx, q in enumerate(qs, 1):
        p = q["payload"]
        print(f"[{idx}] {p['stem']}")
        for i, o in enumerate(p["options"]):
            print(f"    {'ABCD'[i]}. {o}")
        raw = input("你的答案 (A/B/C/D): ").strip().upper()
        ans = "ABCD".find(raw[0]) if raw else -1
        res = engine.submit_answer(store, plugin, scheduler,
                                   user_id=user_id, item_id=q["item_id"], payload=p, user_answer=ans)
        if res["is_correct"]:
            print("  ✓ 答对了\n")
        else:
            print(f"  ✗ 正确答案 {'ABCD'[p['answer']]}")
            for e in res["errors"]:
                print(f"    {e['note_zh']}")
            print("  (已进错题本)\n")
    s = engine.stats(store, user_id=user_id)
    print(f"完成。累计正确率 {s['accuracy']}%，错题本 {s['errors_total']} 条。")


def cmd_review(args):
    store, scheduler, llm, reg, user_id = _bootstrap()
    due = engine.get_due_reviews(store, user_id=user_id)
    if not due:
        print("没有到期的错题，去 practice 做几道吧。")
        return
    print(f"\n复习 {len(due)} 个到期错题：\n")
    for e in due:
        print(f"[{e['skill']}/{e.get('error_type','')}] 正确说法：{e['correct_answer']}")
        if e.get("explanation_zh"):
            print(f"    {e['explanation_zh']}")
        ok = input("记住了吗? (y/n): ").strip().lower().startswith("y")
        engine.apply_review(store, scheduler, error_id=e["id"], box=e["box"], remembered=ok)
        print()
    print("复习完成。")


def cmd_chat(args):
    store, scheduler, llm, reg, user_id = _bootstrap()
    teacher = Teacher(llm)
    history = []
    print("\n和 Iris 用英文聊天(输入 q 退出)。\n")
    print("Iris: Hi! Tell me about your day.")
    while True:
        text = input("you: ").strip()
        if text.lower() in ("q", "quit", "exit"):
            break
        history.append({"role": "user", "content": text})
        turn = teacher.respond(TeacherTurnRequest(history=history))
        history.append({"role": "assistant", "content": turn.reply_en})
        print(f"Iris: {turn.reply_en}")
        if turn.correction:
            c = turn.correction
            print(f"  纠错: {c.original} → {c.better}（{c.note_zh}）")
            store.upsert_error(user_id, {
                "skill": "speaking", "error_type": "对话纠错", "your_answer": c.original,
                "correct_answer": c.better, "explanation_zh": c.note_zh, "box": 1,
            })
        if turn.suggest_break:
            print("  (Iris 觉得可以歇会儿或换个轻松话题)")
        print()


def cmd_stats(args):
    store, scheduler, llm, reg, user_id = _bootstrap()
    s = engine.stats(store, user_id=user_id)
    print(f"\n答题 {s['answered']} · 正确率 {s['accuracy']}% · "
          f"错题 {s['errors_total']}(待复习 {s['errors_due']}，已掌握 {s['mastered']})\n")


def main():
    ap = argparse.ArgumentParser(prog="tutor", description="Iris 英语老师 v0")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("practice"); p.add_argument("--n", type=int, default=5); p.set_defaults(fn=cmd_practice)
    r = sub.add_parser("review"); r.set_defaults(fn=cmd_review)
    c = sub.add_parser("chat"); c.set_defaults(fn=cmd_chat)
    st = sub.add_parser("stats"); st.set_defaults(fn=cmd_stats)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
