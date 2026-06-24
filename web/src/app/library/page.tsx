"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";
import { useAuth } from "@/lib/auth";
import { api, LibraryItem, WritingAttempt } from "@/lib/api";
import { SKILL_LABELS } from "@/lib/skills";

const SKILL_OPTIONS = [
  { value: "", label: "全部题型" },
  { value: "grammar", label: "语法" },
  { value: "reading", label: "读" },
  { value: "listening", label: "听" },
  { value: "speaking", label: "说" },
  { value: "writing", label: "写" },
];

type LibraryTab = "items" | "writing";

export default function LibraryPage() {
  return (
    <Suspense fallback={null}>
      <LibraryPageInner />
    </Suspense>
  );
}

function LibraryPageInner() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [libraryTab, setLibraryTab] = useState<LibraryTab>("items");
  const [skill, setSkill] = useState("");
  const [q, setQ] = useState("");
  const [conceptCode, setConceptCode] = useState("");

  useEffect(() => {
    const s = searchParams.get("skill");
    const c = searchParams.get("concept_code");
    if (s) setSkill(s);
    if (c) setConceptCode(c);
  }, [searchParams]);
  const [items, setItems] = useState<LibraryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [writing, setWriting] = useState<WritingAttempt[]>([]);
  const [writingTotal, setWritingTotal] = useState(0);
  const [selectedWriting, setSelectedWriting] = useState<WritingAttempt | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const loadItems = useCallback(async () => {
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

  const loadWriting = useCallback(async () => {
    if (!user) return;
    setBusy(true);
    try {
      const res = await api.writingHistory();
      setWriting(res.items);
      setWritingTotal(res.total);
      setSelectedWriting(res.items[0] || null);
    } catch {
      setWriting([]);
      setWritingTotal(0);
    } finally {
      setBusy(false);
    }
  }, [user]);

  useEffect(() => {
    if (libraryTab === "items") loadItems();
    else loadWriting();
  }, [libraryTab, loadItems, loadWriting]);

  if (loading || !user) return null;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">题库</h1>
      <p className="mt-1 text-sm text-stone-500">练过的题目与写作档案</p>

      <div className="mt-4 flex gap-2">
        {(
          [
            { id: "items" as const, label: "题库" },
            { id: "writing" as const, label: "写作本" },
          ] as const
        ).map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setLibraryTab(t.id)}
            className={`rounded-xl px-4 py-2 text-sm font-medium ${
              libraryTab === t.id
                ? "bg-iris-600 text-white"
                : "border border-stone-200 bg-white text-stone-600"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {libraryTab === "items" ? (
        <>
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
            <Button onClick={loadItems} disabled={busy} className="w-full sm:w-auto">
              {busy ? "搜索中…" : "搜索"}
            </Button>
          </div>

          <p className="mt-4 text-sm text-stone-500">共 {total} 道题</p>

          {items.length === 0 && !busy ? (
            <Card className="mt-8 text-center">
              <p className="font-medium text-stone-700">还没有这类题目</p>
              <Link href="/practice" className="mt-3 inline-block text-sm text-iris-600 hover:underline">
                去练习
              </Link>
            </Card>
          ) : (
            <ul className="mt-4 space-y-3">
              {items.map((item) => (
                <li key={item.id} className="rounded-2xl border border-stone-200 bg-white p-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-medium text-stone-600">
                      {SKILL_LABELS[item.skill] || item.skill}
                    </span>
                    {item.concept_code && (
                      <span className="rounded-full bg-iris-50 px-2.5 py-0.5 text-xs text-iris-700">
                        {item.concept_code}
                      </span>
                    )}
                  </div>
                  <p className="mt-2 text-sm text-stone-800">{item.stem_preview}</p>
                  <Link href={`/practice/${item.skill}`} className="mt-3 inline-block text-sm text-iris-600">
                    再练同类
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </>
      ) : (
        <>
          <p className="mt-4 text-sm text-stone-500">共 {writingTotal} 篇作文</p>
          {writing.length === 0 && !busy ? (
            <Card className="mt-8 text-center">
              <p className="font-medium text-stone-700">还没有写作记录</p>
              <Link href="/practice/writing" className="mt-3 inline-block text-sm text-iris-600 hover:underline">
                去写作练习
              </Link>
            </Card>
          ) : (
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <ul className="space-y-2">
                {writing.map((w) => {
                  const pct = Math.round((w.score ?? 0) * 100);
                  const active = selectedWriting?.id === w.id;
                  return (
                    <li key={w.id}>
                      <button
                        type="button"
                        onClick={() => setSelectedWriting(w)}
                        className={`w-full rounded-xl border p-3 text-left text-sm ${
                          active ? "border-iris-400 bg-iris-50" : "border-stone-200 bg-white"
                        }`}
                      >
                        <div className="flex justify-between gap-2">
                          <span className="line-clamp-1 font-medium text-stone-800">{w.prompt}</span>
                          <span className="shrink-0 font-semibold text-iris-700">{pct}</span>
                        </div>
                        <p className="mt-1 text-xs text-stone-400">
                          {new Date(w.created_at).toLocaleString()}
                        </p>
                      </button>
                    </li>
                  );
                })}
              </ul>
              {selectedWriting && (
                <Card className="space-y-3">
                  <p className="font-medium text-stone-900">{selectedWriting.prompt}</p>
                  {selectedWriting.guidance && (
                    <p className="text-sm text-stone-500">{selectedWriting.guidance}</p>
                  )}
                  <div>
                    <p className="text-xs font-medium uppercase text-stone-400">你的作文</p>
                    <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed text-stone-700">
                      {selectedWriting.answer}
                    </p>
                  </div>
                  {selectedWriting.comment_zh && (
                    <p className="text-sm text-stone-600">{selectedWriting.comment_zh}</p>
                  )}
                  {selectedWriting.key_words?.length > 0 && (
                    <div>
                      <p className="text-xs font-medium uppercase text-stone-400">重点词</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {selectedWriting.key_words.map((kw, i) => (
                          <span
                            key={i}
                            className="rounded-lg bg-stone-100 px-2 py-1 text-xs text-stone-700"
                            title={kw.definition}
                          >
                            {kw.word}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>
              )}
            </div>
          )}
        </>
      )}
    </AppShell>
  );
}
