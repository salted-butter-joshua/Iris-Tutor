"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { BookOpen, CheckCircle, PenLine, RefreshCw, Target, BookMarked } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatCard } from "@/components/StatCard";
import { useAuth } from "@/lib/auth";
import { api, Stats } from "@/lib/api";
import { PRACTICE_SKILLS } from "@/lib/skills";

export default function StatsPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.stats().then(setStats);
  }, [user]);

  if (loading || !user) return null;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">学习统计</h1>
      <p className="mt-1 text-sm text-stone-500">你的练习与复习概况</p>
      <Link href="/library" className="mt-2 text-sm text-iris-600 hover:underline">
        查看题库
      </Link>

      {stats ? (
        <div className="mt-8 space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <StatCard label="累计答题" value={stats.answered} icon={BookOpen} />
            <StatCard
              label="正确率"
              value={stats.accuracy}
              suffix="%"
              icon={Target}
              accent="text-amber-600"
            />
            <StatCard
              label="写作篇数"
              value={stats.writing_answered}
              icon={PenLine}
              accent="text-violet-600"
            />
            <StatCard
              label="写作均分"
              value={stats.writing_avg_score}
              suffix=""
              icon={PenLine}
              accent="text-violet-600"
            />
            <StatCard
              label="生词本"
              value={stats.wordbook_count}
              icon={BookMarked}
              accent="text-rose-600"
            />
            <StatCard
              label="词汇待复习"
              value={stats.vocab_due}
              icon={RefreshCw}
              accent="text-rose-500"
            />
            <StatCard
              label="错题本"
              value={stats.errors_total}
              icon={RefreshCw}
              accent="text-red-500"
            />
            <StatCard
              label="已掌握"
              value={stats.mastered}
              icon={CheckCircle}
              accent="text-emerald-600"
            />
          </div>

          <div>
            <h2 className="text-sm font-medium text-stone-700">四维能力</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {PRACTICE_SKILLS.map((sk) => {
                const key = `ability_${sk.id}` as keyof Stats;
                const val = stats[key] as number;
                const hasData = stats.answered > 0 && val !== 0.5;
                return (
                  <div
                    key={sk.id}
                    className={`rounded-2xl border p-4 ${sk.bg}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className={`font-medium ${sk.color}`}>{sk.label}</span>
                      <span className="text-sm text-stone-600">{val.toFixed(2)}</span>
                    </div>
                    <div className="mt-2 h-2 rounded-full bg-white/70">
                      <div
                        className="h-full rounded-full bg-current opacity-30"
                        style={{ width: `${Math.min(100, val * 100)}%` }}
                      />
                    </div>
                    {!hasData && sk.status === "available" && (
                      <Link
                        href={sk.href || `/practice/${sk.id}`}
                        className="mt-2 text-xs text-stone-500 hover:underline"
                      >
                        去练习
                      </Link>
                    )}
                    {sk.status === "soon" && (
                      <p className="mt-2 text-xs text-stone-400">即将上线</p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <p className="text-sm text-stone-500">
            待复习错题 {stats.errors_due} 条 · 词汇 {stats.vocab_due} 词 · 写作均分 {stats.writing_avg_score}
          </p>
        </div>
      ) : (
        <p className="mt-8 text-center text-stone-500">加载中…</p>
      )}
    </AppShell>
  );
}
