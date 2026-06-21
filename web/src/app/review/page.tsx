"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { EmptyState } from "@/components/EmptyState";
import { FlashCard } from "@/components/FlashCard";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";

type ReviewItem = {
  id: string;
  your_answer?: string;
  correct_answer: string;
  explanation_zh?: string;
};

export default function ReviewPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [fetching, setFetching] = useState(true);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api
      .dueReviews()
      .then(setItems)
      .finally(() => setFetching(false));
  }, [user]);

  const current = items[index];

  const handleResult = async (remembered: boolean) => {
    if (!current) return;
    await api.submitReview(current.id, remembered);
    setRevealed(false);
    if (index + 1 < items.length) {
      setIndex(index + 1);
    } else {
      setItems([]);
    }
  };

  if (loading || !user) return null;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">错题复习</h1>
      <p className="mt-1 text-sm text-stone-500">
        {items.length > 0
          ? `待复习 ${items.length} 条 · 第 ${index + 1} / ${items.length}`
          : "Leitner 间隔重复"}
      </p>

      <div className="mt-8">
        {fetching ? (
          <p className="text-center text-stone-500">加载中…</p>
        ) : !current ? (
          <EmptyState
            title="没有到期的错题"
            description="去做几道题，错题会自动进入复习计划"
          />
        ) : (
          <FlashCard
            yourAnswer={current.your_answer}
            correctAnswer={current.correct_answer}
            explanation={current.explanation_zh}
            revealed={revealed}
            onReveal={() => setRevealed(true)}
            onRemembered={() => handleResult(true)}
            onForgot={() => handleResult(false)}
          />
        )}
      </div>
    </AppShell>
  );
}
