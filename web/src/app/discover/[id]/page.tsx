"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Card } from "@/components/Card";
import { LoadingSkeleton } from "@/components/LoadingSkeleton";
import { useAuth } from "@/lib/auth";
import { api, type DiscoverDetail } from "@/lib/api";
import { SKILL_LABELS } from "@/lib/skills";

function difficultyLabel(d: number): string {
  if (d < 0.35) return "入门";
  if (d < 0.65) return "中级";
  return "进阶";
}

export default function DiscoverDetailPage() {
  const params = useParams();
  const id = typeof params.id === "string" ? params.id : "";
  const router = useRouter();
  const { user, loading } = useAuth();
  const [detail, setDetail] = useState<DiscoverDetail | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user || !id) return;
    api
      .discoverDetail(id)
      .then(setDetail)
      .catch((e) => setError(e instanceof Error ? e.message : "加载失败"));
  }, [id, user]);

  async function vote(delta: 1 | -1) {
    if (!detail || busy) return;
    setBusy(true);
    setError("");
    try {
      const next = detail.my_vote === delta ? 0 : delta;
      await api.discoverVote(detail.id, next);
      setDetail((d) => {
        if (!d) return d;
        const was = d.my_vote;
        let up = d.upvotes;
        let down = d.downvotes;
        if (was === 1) up -= 1;
        if (was === -1) down -= 1;
        if (next === 1) up += 1;
        if (next === -1) down += 1;
        return { ...d, my_vote: next as -1 | 0 | 1, upvotes: up, downvotes: down };
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "投票失败");
    } finally {
      setBusy(false);
    }
  }

  if (!user || loading) return null;

  if (!detail && !error) {
    return (
      <AppShell>
        <LoadingSkeleton />
      </AppShell>
    );
  }

  if (!detail) {
    return (
      <AppShell>
        <p className="text-rose-600">{error || "未找到"}</p>
        <Link href="/discover" className="mt-4 inline-block text-sm text-iris-600 hover:underline">
          返回 Discover
        </Link>
      </AppShell>
    );
  }

  const practiceHref = (() => {
    if (detail.skill === "vocab") {
      const deckId = detail.deck_id
        || (detail.catalog_label?.startsWith("deck:") ? detail.catalog_label.slice(5) : null);
      if (deckId) return `/vocabulary?deck=${encodeURIComponent(deckId)}`;
      return "/vocabulary";
    }
    if (detail.recommended_item_id) {
      return `/library?concept_code=${encodeURIComponent(detail.recommended_item_id)}&skill=${encodeURIComponent(detail.skill)}`;
    }
    return `/practice/${encodeURIComponent(detail.skill)}`;
  })();

  return (
    <AppShell>
      <Link href="/discover" className="text-sm text-stone-500 hover:text-iris-600">
        ← Discover
      </Link>

      {error && <p className="mt-4 text-sm text-rose-600">{error}</p>}

      <Card className="mt-4 space-y-4">
        <div className="flex flex-wrap gap-2 text-xs text-stone-500">
          <span>{SKILL_LABELS[detail.skill as keyof typeof SKILL_LABELS] || detail.skill}</span>
          <span>{difficultyLabel(detail.difficulty)}</span>
          {detail.catalog_label && <span>{detail.catalog_label}</span>}
        </div>
        <h1 className="text-xl font-semibold text-stone-900">{detail.title}</h1>
        {detail.summary && <p className="text-stone-600">{detail.summary}</p>}
        <p className="text-2xl font-bold text-iris-600">{detail.score}%</p>
        <div className="flex flex-wrap gap-4 text-sm text-stone-600">
          <span>{detail.upvotes} 赞 · {detail.downvotes} 踩</span>
          {detail.attempts > 0 && <span>通关率 {detail.completion_rate}%</span>}
          {detail.avg_score_7d != null && <span>7 日均分 {detail.avg_score_7d}</span>}
        </div>
      </Card>

      {detail.sample_item && (
        <Card className="mt-4 space-y-2">
          <p className="text-sm font-medium text-stone-700">题目预览</p>
          <p className="whitespace-pre-wrap text-stone-800">{detail.sample_item.stem}</p>
          {detail.sample_item.options.length > 0 && (
            <ul className="list-inside list-decimal space-y-1 text-sm text-stone-600">
              {detail.sample_item.options.map((o, i) => (
                <li key={i}>{o}</li>
              ))}
            </ul>
          )}
        </Card>
      )}

      <div className="mt-6 flex flex-wrap gap-3">
        <button
          type="button"
          disabled={busy}
          onClick={() => void vote(1)}
          className={`rounded-xl border px-4 py-2 text-sm disabled:opacity-50 ${
            detail.my_vote === 1
              ? "border-iris-300 bg-iris-50 text-iris-700"
              : "border-stone-200 hover:bg-stone-50"
          }`}
        >
          {detail.my_vote === 1 ? "已赞" : "赞"}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => void vote(-1)}
          className={`rounded-xl border px-4 py-2 text-sm disabled:opacity-50 ${
            detail.my_vote === -1
              ? "border-rose-300 bg-rose-50 text-rose-700"
              : "border-stone-200 hover:bg-stone-50"
          }`}
        >
          {detail.my_vote === -1 ? "已踩" : "踩"}
        </button>
        <Link
          href={practiceHref}
          className="rounded-xl bg-iris-600 px-4 py-2 text-sm font-medium text-white hover:bg-iris-700"
        >
          {detail.recommended_item_id ? "去题库开练" : detail.skill === "vocab" ? "去学习词库" : "去练习"}
        </Link>
      </div>
    </AppShell>
  );
}
