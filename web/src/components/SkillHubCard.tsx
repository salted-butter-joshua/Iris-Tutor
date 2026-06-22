"use client";

import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { PracticeSkillMeta, HubCardMeta } from "@/lib/skills";

export function SkillHubCard({
  skill,
  ability,
  badgeText,
}: {
  skill: HubCardMeta;
  ability?: number;
  badgeText?: string;
}) {
  const badge =
    badgeText ??
    (skill.status === "available"
      ? "可练习"
      : skill.status === "chat"
        ? "去对话"
        : "即将上线");

  const inner = (
    <div
      className={`flex h-full flex-col rounded-2xl border p-5 transition-all ${skill.bg} ${
        skill.status === "available" || skill.status === "chat"
          ? "hover:-translate-y-0.5 hover:shadow-md cursor-pointer"
          : "opacity-80"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className={`text-lg font-semibold ${skill.color}`}>{skill.label}</p>
          <p className="mt-1 text-sm text-stone-600">{skill.subtitle}</p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
            skill.status === "available"
              ? "bg-white/80 text-stone-700"
              : skill.status === "chat"
                ? "bg-amber-100 text-amber-800"
                : "bg-white/60 text-stone-500"
          }`}
        >
          {badge}
        </span>
      </div>
      {ability !== undefined && skill.status === "available" && (
        <div className="mt-4">
          <div className="flex justify-between text-xs text-stone-500">
            <span>能力值</span>
            <span>{ability.toFixed(2)}</span>
          </div>
          <div className="mt-1 h-1.5 rounded-full bg-white/70">
            <div
              className="h-full rounded-full bg-current opacity-40"
              style={{ width: `${Math.min(100, ability * 100)}%` }}
            />
          </div>
        </div>
      )}
      {(skill.status === "available" || skill.status === "chat") && (
        <div className="mt-auto pt-4 flex items-center gap-1 text-sm font-medium text-stone-600">
          进入
          <ChevronRight className="h-4 w-4" />
        </div>
      )}
    </div>
  );

  if (skill.href && skill.status !== "soon") {
    return (
      <Link href={skill.href} className="block h-full">
        {inner}
      </Link>
    );
  }
  return inner;
}
