"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, ListeningCorpusItem, ListeningMode, ListeningSource } from "@/lib/api";
import { Button } from "./Button";

const MODES: { id: ListeningMode; label: string; hint: string }[] = [
  { id: "single", label: "一段一题", hint: "每段听力材料只跟一道题，适合精听" },
  { id: "set", label: "一段多题", hint: "同一段材料连做 2–3 题，接近考试片段" },
  { id: "dictation", label: "听写", hint: "听录音输入原文，词级评分反馈" },
  { id: "passive", label: "纯听精听", hint: "只听材料、无选择题，带字幕同步" },
];

const SOURCES: { id: ListeningSource; label: string; hint: string }[] = [
  { id: "ai", label: "AI 生成", hint: "按你的难度即时出题" },
  { id: "corpus", label: "公共语料库", hint: "TED / BBC 等，支持原视频链接与字幕" },
];

export function ListeningStartPanel({
  questionCount,
  onQuestionCount,
  onStart,
}: {
  questionCount: number;
  onQuestionCount: (n: number) => void;
  onStart: (opts: {
    listening_mode: ListeningMode;
    listening_source: ListeningSource;
    corpus_id?: string;
  }) => void;
}) {
  const [mode, setMode] = useState<ListeningMode>("single");
  const [source, setSource] = useState<ListeningSource>("ai");
  const [corpus, setCorpus] = useState<ListeningCorpusItem[]>([]);
  const [corpusId, setCorpusId] = useState<string | null>(null);
  const [loadingCorpus, setLoadingCorpus] = useState(false);

  useEffect(() => {
    if (source !== "corpus" && mode !== "passive") return;
    setLoadingCorpus(true);
    api
      .listeningCorpus()
      .then((rows) => {
        setCorpus(rows);
        setCorpusId(null);
      })
      .catch(() => setCorpus([]))
      .finally(() => setLoadingCorpus(false));
  }, [source, mode]);

  useEffect(() => {
    if (mode === "passive") setSource("corpus");
    if (mode === "dictation" && source === "ai") return;
  }, [mode, source]);

  const showCorpusPicker = source === "corpus" || mode === "passive";
  const comprehensionMode = mode === "single" || mode === "set";

  return (
    <div className="mt-8 space-y-8">
      <section>
        <h2 className="text-sm font-semibold text-stone-700">练习模式</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setMode(m.id)}
              className={`rounded-2xl border p-4 text-left transition-colors ${
                mode === m.id
                  ? "border-sky-500 bg-sky-50 ring-1 ring-sky-200"
                  : "border-stone-200 bg-white hover:border-sky-200"
              }`}
            >
              <p className="font-medium text-stone-900">{m.label}</p>
              <p className="mt-1 text-xs text-stone-500">{m.hint}</p>
            </button>
          ))}
        </div>
      </section>

      {comprehensionMode && (
        <section>
          <h2 className="text-sm font-semibold text-stone-700">语料来源</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {SOURCES.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setSource(s.id)}
                className={`rounded-2xl border p-4 text-left transition-colors ${
                  source === s.id
                    ? "border-sky-500 bg-sky-50 ring-1 ring-sky-200"
                    : "border-stone-200 bg-white hover:border-sky-200"
                }`}
              >
                <p className="font-medium text-stone-900">{s.label}</p>
                <p className="mt-1 text-xs text-stone-500">{s.hint}</p>
              </button>
            ))}
          </div>
        </section>
      )}

      {mode === "dictation" && (
        <section>
          <h2 className="text-sm font-semibold text-stone-700">听写语料</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {SOURCES.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setSource(s.id)}
                className={`rounded-2xl border p-4 text-left ${
                  source === s.id ? "border-violet-500 bg-violet-50" : "border-stone-200 bg-white"
                }`}
              >
                <p className="font-medium">{s.label}</p>
                <p className="mt-1 text-xs text-stone-500">{s.hint}</p>
              </button>
            ))}
          </div>
        </section>
      )}

      {showCorpusPicker && (
        <section>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-stone-700">选择语料（可选）</h2>
            <Link href="/practice/listening/corpus" className="text-xs text-sky-600 hover:underline">
              管理 / 上传语料 →
            </Link>
          </div>
          <p className="mt-1 text-xs text-stone-500">
            内置 TED 风格材料含字幕时间轴；上传音频后优先播放真人录音
          </p>
          {loadingCorpus ? (
            <p className="mt-3 text-sm text-stone-400">加载语料库…</p>
          ) : (
            <div className="mt-3 space-y-2">
              <button
                type="button"
                onClick={() => setCorpusId(null)}
                className={`w-full rounded-xl border px-4 py-3 text-left text-sm ${
                  corpusId === null ? "border-sky-500 bg-sky-50" : "border-stone-200 bg-white"
                }`}
              >
                自动推荐
              </button>
              {corpus.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setCorpusId(c.id)}
                  className={`w-full rounded-xl border px-4 py-3 text-left ${
                    corpusId === c.id
                      ? "border-sky-500 bg-sky-50"
                      : "border-stone-200 bg-white hover:border-sky-200"
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-medium text-stone-900">{c.title}</span>
                    <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[10px] text-stone-600">
                      {c.source_label}
                    </span>
                    {c.has_subtitles && (
                      <span className="text-[10px] text-sky-600">字幕</span>
                    )}
                    {c.audio_url && (
                      <span className="text-[10px] text-emerald-600">原声</span>
                    )}
                    {c.external_url && (
                      <span className="text-[10px] text-amber-600">TED</span>
                    )}
                    {!comprehensionMode && (
                      <span className="text-[10px] text-stone-400">
                        难度 {c.difficulty.toFixed(2)}
                      </span>
                    )}
                    {comprehensionMode && (
                      <span className="text-[10px] text-stone-400">
                        {c.question_count} 题 · 难度 {c.difficulty.toFixed(2)}
                      </span>
                    )}
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-stone-500">{c.excerpt}</p>
                </button>
              ))}
            </div>
          )}
        </section>
      )}

      <section>
        <h2 className="text-sm font-semibold text-stone-700">题量</h2>
        <div className="mt-3 flex justify-center gap-2">
          {[5, 10].map((n) => (
            <button
              key={n}
              type="button"
              onClick={() => onQuestionCount(n)}
              className={`rounded-xl px-4 py-2 text-sm font-medium ${
                questionCount === n
                  ? "bg-sky-600 text-white"
                  : "border border-stone-200 bg-white text-stone-600"
              }`}
            >
              {mode === "passive" ? `${n} 段` : `${n} 题`}
            </button>
          ))}
        </div>
      </section>

      <div className="flex justify-center">
        <Button
          className="px-8 py-3 text-base"
          onClick={() =>
            onStart({
              listening_mode: mode,
              listening_source: mode === "passive" ? "corpus" : source,
              corpus_id: corpusId || undefined,
            })
          }
        >
          开始听力练习
        </Button>
      </div>
    </div>
  );
}
