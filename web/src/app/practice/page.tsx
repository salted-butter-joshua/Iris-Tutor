"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { SkillHubCard } from "@/components/SkillHubCard";
import { useAuth } from "@/lib/auth";
import { api, Stats } from "@/lib/api";
import { PRACTICE_SKILLS, PracticeSkillId, PRONUNCIATION_HUB, VOCAB_HUB } from "@/lib/skills";

function abilityFor(stats: Stats | null, id: PracticeSkillId): number | undefined {
  if (!stats) return undefined;
  const key = `ability_${id}` as keyof Stats;
  const v = stats[key];
  return typeof v === "number" ? v : undefined;
}

export default function PracticeHubPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.stats().then(setStats).catch(() => {});
  }, [user]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-stone-500">加载中…</p>
      </div>
    );
  }

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">今天练什么？</h1>
      <p className="mt-1 text-sm text-stone-500">听、说、读、写 — 卡片流统一练习体验</p>
      <div className="mt-4 flex gap-3 text-sm">
        <Link href="/library" className="text-iris-600 hover:underline">题库检索</Link>
        <Link href="/chat" className="text-stone-500 hover:text-stone-800">和 Iris 对话</Link>
      </div>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">
        {PRACTICE_SKILLS.map((skill) => (
          <SkillHubCard
            key={skill.id}
            skill={skill}
            ability={abilityFor(stats, skill.id)}
          />
        ))}
        <SkillHubCard
          skill={VOCAB_HUB}
          badgeText={
            stats && stats.vocab_due > 0
              ? `${stats.vocab_due} 词待复习`
              : stats && stats.wordbook_count > 0
                ? `${stats.wordbook_count} 词`
                : "查词 · 复习"
          }
        />
        <SkillHubCard skill={PRONUNCIATION_HUB} badgeText="跟读评分" />
      </div>
    </AppShell>
  );
}
