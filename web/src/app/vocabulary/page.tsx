"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Download, Search, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";
import { WordPopover } from "@/components/WordPopover";
import { useAuth } from "@/lib/auth";
import { api, PublicVocabDeck, VocabReviewItem, WordbookItem } from "@/lib/api";

type Tab = "review" | "wordbook" | "decks" | "search";

const WORDBOOK_PAGE = 100;

function sourceLabel(source?: string) {
  if (!source) return "";
  if (source.startsWith("public:")) return `词库 ${source.slice(7)}`;
  return source;
}

export default function VocabularyPage() {
  return (
    <Suspense fallback={null}>
      <VocabularyPageInner />
    </Suspense>
  );
}

function VocabularyPageInner() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const deckParam = searchParams.get("deck");
  const [tab, setTab] = useState<Tab>(deckParam ? "decks" : "review");
  const [due, setDue] = useState<VocabReviewItem[]>([]);
  const [dueTotal, setDueTotal] = useState(0);
  const [dueHasMore, setDueHasMore] = useState(false);
  const [wordbook, setWordbook] = useState<WordbookItem[]>([]);
  const [wordbookTotal, setWordbookTotal] = useState(0);
  const [wordbookHasMore, setWordbookHasMore] = useState(false);
  const [sourceFilter, setSourceFilter] = useState("");
  const [summary, setSummary] = useState({ total: 0, due: 0 });
  const [decks, setDecks] = useState<PublicVocabDeck[]>([]);
  const [importing, setImporting] = useState<string | null>(null);
  const [importMsg, setImportMsg] = useState("");
  const [query, setQuery] = useState("");
  const [searchWord, setSearchWord] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [defLoading, setDefLoading] = useState(false);
  const [idx, setIdx] = useState(0);
  const [wordbookBusy, setWordbookBusy] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const loadSummary = useCallback(async () => {
    const s = await api.vocabSummary();
    setSummary(s);
    return s;
  }, []);

  const loadDue = useCallback(async () => {
    const res = await api.dueVocab(50);
    setDue(res.items);
    setDueTotal(res.total_due);
    setDueHasMore(res.has_more);
    setIdx(0);
    setRevealed(false);
    return res;
  }, []);

  const loadWordbook = useCallback(
    async (opts?: { append?: boolean; source?: string; offset?: number }) => {
      const src = opts?.source ?? sourceFilter;
      const offset = opts?.offset ?? 0;
      setWordbookBusy(true);
      try {
        const res = await api.wordbook({
          limit: WORDBOOK_PAGE,
          offset,
          source: src || undefined,
        });
        setWordbook((prev) => (opts?.append ? [...prev, ...res.items] : res.items));
        setWordbookTotal(res.total);
        setWordbookHasMore(res.has_more);
      } finally {
        setWordbookBusy(false);
      }
    },
    [sourceFilter],
  );

  const load = useCallback(async () => {
    if (!user) return;
    const [, , deckRes] = await Promise.all([
      loadSummary(),
      loadDue(),
      api.publicVocabDecks().catch(() => ({ decks: [] as PublicVocabDeck[] })),
      loadWordbook({ source: sourceFilter }),
    ]);
    setDecks(deckRes.decks);
  }, [user, loadSummary, loadDue, loadWordbook, sourceFilter]);

  useEffect(() => {
    if (deckParam) setTab("decks");
  }, [deckParam]);

  useEffect(() => {
    void load();
  }, [user]);

  useEffect(() => {
    if (!user) return;
    void loadWordbook({ source: sourceFilter });
  }, [sourceFilter, user]);

  const current = due[idx];

  useEffect(() => {
    setRevealed(false);
    setDefLoading(false);
  }, [current?.id]);

  useEffect(() => {
    if (!current?.id || current.definition) return;
    let cancelled = false;
    api
      .enrichVocabWord(current.id)
      .then((enriched) => {
        if (!cancelled) {
          setDue((prev) => prev.map((w) => (w.id === enriched.id ? enriched : w)));
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [current?.id, current?.definition]);

  const revealDefinition = async () => {
    if (!current) return;
    if (current.definition) {
      setRevealed(true);
      return;
    }
    setDefLoading(true);
    try {
      const enriched = await api.enrichVocabWord(current.id);
      setDue((prev) => prev.map((w) => (w.id === enriched.id ? enriched : w)));
      setRevealed(true);
    } catch (e) {
      setRevealed(true);
    } finally {
      setDefLoading(false);
    }
  };

  const handleReview = async (remembered: boolean) => {
    if (!current) return;
    await api.submitVocabReview(current.id, remembered);
    setRevealed(false);
    if (idx + 1 < due.length) {
      setIdx(idx + 1);
      setSummary((s) => ({ ...s, due: Math.max(0, s.due - 1) }));
      setDueTotal((n) => Math.max(0, n - 1));
    } else {
      await loadDue();
      await loadSummary();
    }
  };

  const doSearch = () => {
    const w = query.trim();
    if (w) setSearchWord(w);
  };

  const removeWord = async (id: string) => {
    await api.removeFromWordbook(id);
    setWordbook((prev) => prev.filter((w) => w.id !== id));
    setWordbookTotal((n) => Math.max(0, n - 1));
    setSummary((s) => ({ total: Math.max(0, s.total - 1), due: s.due }));
  };

  const importDeck = async (deckId: string) => {
    setImporting(deckId);
    setImportMsg("");
    try {
      const res = await api.importPublicDeck(deckId);
      setImportMsg(
        `已导入 ${res.added} / ${res.total} 个词${res.skipped ? `，跳过 ${res.skipped} 个` : ""}。` +
          (res.note ? ` ${res.note}` : ""),
      );
      await Promise.all([loadSummary(), loadDue(), loadWordbook({ source: sourceFilter })]);
    } catch (e) {
      setImportMsg(e instanceof Error ? e.message : "导入失败");
    } finally {
      setImporting(null);
    }
  };

  if (loading || !user) return null;

  const tabs: { id: Tab; label: string; count?: number }[] = [
    { id: "review", label: "复习", count: summary.due },
    { id: "wordbook", label: "生词本", count: summary.total },
    { id: "decks", label: "公共词库", count: decks.length },
    { id: "search", label: "查词" },
  ];

  const deckSources = [
    { value: "", label: "全部来源" },
    ...decks.map((d) => ({
      value: `public:${d.id}`,
      label: d.title,
    })),
    { value: "search", label: "查词收藏" },
  ];

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">词汇</h1>
      <p className="mt-1 text-sm text-stone-500">
        查词、收藏生词、Leitner 间隔复习 · 生词本共 {summary.total} 词
      </p>

      <div className="mt-6 flex gap-2 flex-wrap">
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
              <p className="mt-1 text-sm text-stone-500">
                {summary.total > 0
                  ? "已复习完当前批次，稍后再来或继续导入词库"
                  : "从公共词库导入，或在阅读/听力中点击单词加入生词本"}
              </p>
            </Card>
          ) : (
            <Card>
              <p className="text-xs text-stone-400">
                本批第 {idx + 1} / {due.length}
                {dueTotal > due.length ? ` · 全库待复习 ${dueTotal} 词` : ""}
                {" · "}盒子 {current.box}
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
                  <p className="mt-2 text-stone-700">
                    {current.definition || "释义加载中…"}
                  </p>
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
                <Button
                  className="mt-6 w-full"
                  disabled={defLoading}
                  onClick={() => void revealDefinition()}
                >
                  {defLoading ? "加载释义…" : "显示释义"}
                </Button>
              )}
              {dueHasMore && idx + 1 >= due.length && (
                <Button
                  className="mt-4 w-full"
                  variant="secondary"
                  onClick={() => void loadDue()}
                >
                  加载下一批复习
                </Button>
              )}
            </Card>
          )
        )}

        {tab === "wordbook" && (
          <>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <select
                value={sourceFilter}
                onChange={(e) => setSourceFilter(e.target.value)}
                className="rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm"
              >
                {deckSources.map((o) => (
                  <option key={o.value || "all"} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
              <span className="text-xs text-stone-500">
                共 {wordbookTotal} 词
                {wordbook.length < wordbookTotal ? `，已显示 ${wordbook.length}` : ""}
              </span>
            </div>
            {wordbook.length === 0 ? (
              <Card className="text-center text-sm text-stone-500">生词本还是空的</Card>
            ) : (
              <>
                <ul className="space-y-3">
                  {wordbook.map((w) => (
                    <li key={w.id} className="rounded-2xl border border-stone-200 bg-white p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-semibold text-stone-900">{w.word}</p>
                          {w.phonetic && <p className="text-xs text-stone-400">{w.phonetic}</p>}
                          <p className="mt-1 text-sm text-stone-600">
                            {w.definition || "（释义待加载）"}
                          </p>
                          {w.source && (
                            <p className="mt-1 text-xs text-stone-400">
                              来源: {sourceLabel(w.source)}
                              {w.context ? ` · ${w.context}` : ""}
                            </p>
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
                {wordbookHasMore && (
                  <div className="mt-4 text-center">
                    <Button
                      type="button"
                      variant="secondary"
                      disabled={wordbookBusy}
                      onClick={() =>
                        void loadWordbook({
                          append: true,
                          source: sourceFilter,
                          offset: wordbook.length,
                        })
                      }
                    >
                      加载更多
                    </Button>
                  </div>
                )}
              </>
            )}
          </>
        )}

        {tab === "decks" && decks.length > 0 && (
          <div className="space-y-4">
            <p className="text-xs text-stone-500">
              导入后写入同一本生词本，按来源标记；重复词会更新释义与来源，不会重复计数。
            </p>
            {importMsg && <p className="text-sm text-iris-700">{importMsg}</p>}
            <ul className="space-y-3">
              {decks.map((deck) => (
                <li
                  key={deck.id}
                  className={`rounded-2xl border bg-white p-4 ${
                    deckParam === deck.id ? "border-iris-300 ring-1 ring-iris-100" : "border-stone-200"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-stone-900">{deck.title}</p>
                      {deck.level && (
                        <span className="mt-1 inline-block rounded-full bg-stone-100 px-2 py-0.5 text-xs text-stone-600">
                          {deck.level}
                        </span>
                      )}
                      <p className="mt-2 text-sm text-stone-600">{deck.description}</p>
                      <p className="mt-1 text-xs text-stone-400">{deck.word_count} 词</p>
                    </div>
                    <Button
                      type="button"
                      variant="secondary"
                      disabled={importing === deck.id}
                      onClick={() => void importDeck(deck.id)}
                      className="shrink-0 inline-flex items-center gap-1.5"
                    >
                      <Download className="h-4 w-4" />
                      {importing === deck.id ? "导入中…" : "导入生词本"}
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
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
