"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Search, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";
import { WordPopover } from "@/components/WordPopover";
import { useAuth } from "@/lib/auth";
import { api, VocabReviewItem, WordbookItem } from "@/lib/api";

type Tab = "review" | "wordbook" | "search";

export default function VocabularyPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [tab, setTab] = useState<Tab>("review");
  const [due, setDue] = useState<VocabReviewItem[]>([]);
  const [wordbook, setWordbook] = useState<WordbookItem[]>([]);
  const [query, setQuery] = useState("");
  const [searchWord, setSearchWord] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const load = useCallback(async () => {
    if (!user) return;
    const [d, w] = await Promise.all([api.dueVocab(), api.wordbook()]);
    setDue(d);
    setWordbook(w);
  }, [user]);

  useEffect(() => {
    load();
  }, [load]);

  const current = due[idx];

  const handleReview = async (remembered: boolean) => {
    if (!current) return;
    await api.submitVocabReview(current.id, remembered);
    setRevealed(false);
    if (idx + 1 < due.length) {
      setIdx(idx + 1);
    } else {
      setIdx(0);
      const d = await api.dueVocab();
      setDue(d);
    }
  };

  const doSearch = () => {
    const w = query.trim();
    if (w) setSearchWord(w);
  };

  const removeWord = async (id: string) => {
    await api.removeFromWordbook(id);
    setWordbook((prev) => prev.filter((w) => w.id !== id));
  };

  if (loading || !user) return null;

  const tabs: { id: Tab; label: string; count?: number }[] = [
    { id: "review", label: "复习", count: due.length },
    { id: "wordbook", label: "生词本", count: wordbook.length },
    { id: "search", label: "查词" },
  ];

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">词汇</h1>
      <p className="mt-1 text-sm text-stone-500">查词、收藏生词、Leitner 间隔复习</p>

      <div className="mt-6 flex gap-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-4 py-2 text-sm font-medium ${
              tab === t.id
                ? "bg-iris-600 text-white"
                : "border border-stone-200 bg-white text-stone-600"
            }`}
          >
            {t.label}
            {t.count !== undefined && t.count > 0 && (
              <span className="ml-1.5 rounded-full bg-white/20 px-1.5 text-xs">
                {t.count}
              </span>
            )}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === "review" && (
          !current ? (
            <Card className="text-center">
              <p className="font-medium text-stone-700">今日没有待复习的生词</p>
              <p className="mt-1 text-sm text-stone-500">阅读或听力中点击单词加入生词本</p>
            </Card>
          ) : (
            <Card>
              <p className="text-xs text-stone-400">
                第 {idx + 1} / {due.length} · 盒子 {current.box}
              </p>
              <p className="mt-4 text-3xl font-semibold text-stone-900">{current.word}</p>
              {current.phonetic && (
                <p className="mt-1 text-sm text-stone-500">{current.phonetic}</p>
              )}
              {revealed ? (
                <>
                  {current.pos && (
                    <span className="mt-3 inline-block rounded-full bg-iris-50 px-2 py-0.5 text-xs text-iris-700">
                      {current.pos}
                    </span>
                  )}
                  <p className="mt-2 text-stone-700">{current.definition}</p>
                  {current.example && (
                    <p className="mt-2 text-sm italic text-stone-500">{current.example}</p>
                  )}
                  <div className="mt-6 flex gap-3">
                    <Button className="flex-1" variant="secondary" onClick={() => handleReview(false)}>
                      忘了
                    </Button>
                    <Button className="flex-1" onClick={() => handleReview(true)}>
                      记住了
                    </Button>
                  </div>
                </>
              ) : (
                <Button className="mt-6 w-full" onClick={() => setRevealed(true)}>
                  显示释义
                </Button>
              )}
            </Card>
          )
        )}

        {tab === "wordbook" && (
          wordbook.length === 0 ? (
            <Card className="text-center text-sm text-stone-500">生词本还是空的</Card>
          ) : (
            <ul className="space-y-3">
              {wordbook.map((w) => (
                <li key={w.id} className="rounded-2xl border border-stone-200 bg-white p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-semibold text-stone-900">{w.word}</p>
                      {w.phonetic && <p className="text-xs text-stone-400">{w.phonetic}</p>}
                      <p className="mt-1 text-sm text-stone-600">{w.definition}</p>
                      {w.source && (
                        <p className="mt-1 text-xs text-stone-400">来源: {w.source}</p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => removeWord(w.id)}
                      className="rounded-lg p-2 text-stone-400 hover:bg-red-50 hover:text-red-600"
                      aria-label="删除"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )
        )}

        {tab === "search" && (
          <div className="space-y-4">
            <div className="flex gap-2">
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && doSearch()}
                placeholder="输入英文单词…"
                className="flex-1 rounded-xl border border-stone-200 px-4 py-2 text-sm"
              />
              <Button onClick={doSearch}>
                <Search className="h-4 w-4" />
              </Button>
            </div>
            {searchWord && (
              <WordPopover
                word={searchWord}
                anchorRect={null}
                onClose={() => setSearchWord(null)}
                source="search"
              />
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
