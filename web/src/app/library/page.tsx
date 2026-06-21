"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { useAuth } from "@/lib/auth";
import { api, LibraryItem } from "@/lib/api";
import { SKILL_LABELS } from "@/lib/skills";

const SKILL_OPTIONS = [
  { value: "", label: "全部题型" },
  { value: "grammar", label: "语法" },
  { value: "reading", label: "读" },
  { value: "listening", label: "听" },
  { value: "speaking", label: "说" },
  { value: "writing", label: "写" },
];

export default function LibraryPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [skill, setSkill] = useState("");
  const [q, setQ] = useState("");
  const [conceptCode, setConceptCode] = useState("");
  const [items, setItems] = useState<LibraryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const load = useCallback(async () => {
    if (!user) return;
    setBusy(true);
    try {
      const res = await api.listItems({
        skill: skill || undefined,
        q: q || undefined,
        concept_code: conceptCode || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch {
      setItems([]);
      setTotal(0);
    } finally {
      setBusy(false);
    }
  }, [user, skill, q, conceptCode]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading || !user) return null;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">题库</h1>
      <p className="mt-1 text-sm text-stone-500">按题型、考点筛选你练过的题目</p>

      <div className="mt-6 space-y-3 rounded-2xl border border-stone-200 bg-white p-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <select
            value={skill}
            onChange={(e) => setSkill(e.target.value)}
            className="rounded-xl border border-stone-200 px-3 py-2 text-sm"
          >
            {SKILL_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="考点标签，如 grammar.tense"
            value={conceptCode}
            onChange={(e) => setConceptCode(e.target.value)}
            className="rounded-xl border border-stone-200 px-3 py-2 text-sm"
          />
        </div>
        <input
          type="search"
          placeholder="关键词搜索题干…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="w-full rounded-xl border border-stone-200 px-3 py-2 text-sm"
        />
        <Button onClick={load} disabled={busy} className="w-full sm:w-auto">
          {busy ? "搜索中…" : "搜索"}
        </Button>
      </div>

      <p className="mt-4 text-sm text-stone-500">共 {total} 道题</p>

      {items.length === 0 && !busy ? (
        <div className="mt-8">
          <EmptyState
          title="还没有这类题目"
          description="去练习页开始，题目会自动收录到这里"
          action={
            <Link href="/practice">
              <Button>去练习</Button>
            </Link>
          }
          />
        </div>
      ) : (
        <ul className="mt-4 space-y-3">
          {items.map((item) => (
            <li
              key={item.id}
              className="rounded-2xl border border-stone-200 bg-white p-4"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-medium text-stone-600">
                  {SKILL_LABELS[item.skill] || item.skill}
                </span>
                {item.concept_code && (
                  <span className="rounded-full bg-iris-50 px-2.5 py-0.5 text-xs text-iris-700">
                    {item.concept_code}
                  </span>
                )}
                <span className="text-xs text-stone-400">
                  难度 {item.difficulty.toFixed(2)}
                </span>
              </div>
              <p className="mt-2 text-sm text-stone-800">{item.stem_preview}</p>
              {item.last_attempt_at && (
                <p className="mt-1 text-xs text-stone-400">
                  最近练习 {new Date(item.last_attempt_at).toLocaleDateString()}
                </p>
              )}
              <div className="mt-3">
                <Link href={`/practice/${item.skill}`}>
                  <Button variant="secondary" className="text-sm">
                    再练同类
                  </Button>
                </Link>
              </div>
            </li>
          ))}
        </ul>
      )}
    </AppShell>
  );
}
