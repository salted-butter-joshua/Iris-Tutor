"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { RefreshCw } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";
import { LoadingSkeleton } from "@/components/LoadingSkeleton";
import { useAuth } from "@/lib/auth";
import { api, type DiscoverRanking, type DiscoverWeek } from "@/lib/api";
import { SKILL_LABELS } from "@/lib/skills";

const DISCOVER_SKILLS = ["grammar", "listening", "reading", "writing", "speaking", "vocab"] as const;

const DIFFICULTY_OPTIONS = [
  { value: "all", label: "全部难度" },
  { value: "beginner", label: "入门" },
  { value: "intermediate", label: "中级" },
  { value: "advanced", label: "进阶" },
] as const;

function difficultyLabel(d: number): string {
  if (d < 0.35) return "入门";
  if (d < 0.65) return "中级";
  return "进阶";
}

export default function DiscoverPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [rankings, setRankings] = useState<DiscoverRanking[]>([]);
  const [weeks, setWeeks] = useState<DiscoverWeek[]>([]);
  /** 空字符串表示本周（默认） */
  const [week, setWeek] = useState("");
  const [skill, setSkill] = useState("");
  const [difficulty, setDifficulty] = useState("all");
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [weekLabel, setWeekLabel] = useState("");
  const [busy, setBusy] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const refreshWeeks = useCallback(async () => {
    try {
      const res = await api.discoverWeeks();
      setWeeks(res.weeks);
    } catch {
      setWeeks([]);
    }
  }, []);

  const load = useCallback(
    async (opts?: { page?: number; append?: boolean; refresh?: boolean }) => {
      if (!user) return;
      const nextPage = opts?.page ?? 1;
      setBusy(!opts?.append);
      setError("");
      try {
        const res = await api.discoverFeed({
          week: week || undefined,
          skill: skill || undefined,
          difficulty,
          page: nextPage,
          refresh: opts?.refresh,
        });
        setRankings((prev) => (opts?.append ? [...prev, ...res.rankings] : res.rankings));
        setHasMore(res.has_more);
        setWeekLabel(res.week_label);
        setPage(nextPage);
        if (res.rankings.length > 0 || opts?.refresh) {
          void refreshWeeks();
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : "加载失败");
        if (!opts?.append) setRankings([]);
      } finally {
        setBusy(false);
      }
    },
    [user, week, skill, difficulty, refreshWeeks],
  );

  useEffect(() => {
    if (!user) return;
    void load({ page: 1 });
  }, [user, week, skill, difficulty, load]);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await api.discoverRefresh();
      await load({ page: 1, refresh: true });
    } catch (e) {
      setError(e instanceof Error ? e.message : "刷新失败");
    } finally {
      setRefreshing(false);
    }
  };

  if (loading || !user) return null;

  const rankOffset = (page - 1) * 20;
  const showWeekPicker = weeks.length > 1;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">Discover</h1>
      <p className="mt-1 text-sm text-stone-500">
        社区热度 + 通关数据综合排名{weekLabel ? ` · ${weekLabel}` : ""}
      </p>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {showWeekPicker && (
          <select
            value={week || weeks.find((w) => w.is_current)?.week_key || weeks[0]?.week_key || ""}
            onChange={(e) => setWeek(e.target.value)}
            className="rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm"
          >
            {weeks.map((w) => (
              <option key={w.week_key} value={w.week_key}>
                {w.label}
                {w.is_current ? "（本周）" : ""}
              </option>
            ))}
          </select>
        )}
        <select
          value={skill}
          onChange={(e) => setSkill(e.target.value)}
          className="rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm"
        >
          <option value="">全部题型</option>
          {DISCOVER_SKILLS.map((k) => (
            <option key={k} value={k}>
              {SKILL_LABELS[k] || k}
            </option>
          ))}
        </select>
        <select
          value={difficulty}
          onChange={(e) => setDifficulty(e.target.value)}
          className="rounded-xl border border-stone-200 bg-white px-3 py-2 text-sm"
        >
          {DIFFICULTY_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <Button
          type="button"
          variant="secondary"
          disabled={refreshing}
          onClick={() => void handleRefresh()}
          className="inline-flex items-center gap-1.5"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
          刷新排名
        </Button>
      </div>

      {error && <p className="mt-4 text-sm text-rose-600">{error}</p>}

      {busy ? (
        <div className="mt-6">
          <LoadingSkeleton />
        </div>
      ) : rankings.length > 0 ? (
        <>
          <ul className="mt-6 space-y-3">
            {rankings.map((row, idx) => (
              <li key={row.id}>
                <Link href={`/discover/${row.id}`}>
                  <Card className="transition hover:border-iris-200 hover:shadow-md !p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0 flex-1">
                        <p className="text-xs text-stone-500">
                          #{rankOffset + idx + 1} · {SKILL_LABELS[row.skill] || row.skill}
                          · {difficultyLabel(row.difficulty)}
                        </p>
                        <p className="mt-1 font-medium text-stone-900 line-clamp-2">{row.title}</p>
                        {row.summary && (
                          <p className="mt-1 text-sm text-stone-500 line-clamp-1">{row.summary}</p>
                        )}
                        <p className="mt-2 text-xs text-stone-500">
                          {row.upvotes} 赞 · {row.downvotes} 踩
                          {row.attempts > 0 && ` · 通关率 ${row.completion_rate}%`}
                        </p>
                      </div>
                      <span className="shrink-0 text-lg font-bold text-iris-600">{row.score}%</span>
                    </div>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
          {hasMore && (
            <div className="mt-6 text-center">
              <Button
                type="button"
                variant="secondary"
                disabled={busy}
                onClick={() => void load({ page: page + 1, append: true })}
              >
                加载更多
              </Button>
            </div>
          )}
        </>
      ) : null}
    </AppShell>
  );
}
