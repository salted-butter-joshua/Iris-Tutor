"use client";

import { GradeResult } from "@/lib/api";
import { Card } from "./Card";

/** 听写词级反馈 */
export function DictationFeedback({ result }: { result: GradeResult }) {
  const pct = Math.round((result.dictation_score ?? result.score ?? 0) * 100);
  const ok = result.is_correct === true;

  return (
    <Card className={ok ? "border-emerald-200 bg-emerald-50/50" : "border-amber-200 bg-amber-50/50"}>
      <div className="flex items-center justify-between">
        <p className={`font-medium ${ok ? "text-emerald-700" : "text-amber-700"}`}>
          听写评分
        </p>
        <span className={`text-2xl font-semibold ${ok ? "text-emerald-700" : "text-amber-700"}`}>
          {pct}
          <span className="text-sm text-stone-400"> / 100</span>
        </span>
      </div>
      {result.comment_zh && <p className="mt-2 text-sm text-stone-600">{result.comment_zh}</p>}
      {result.errors.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {result.errors.map((e, i) => {
            const isMissing = e.original === "(漏)";
            const isExtra = e.correction === "(去掉)";
            return (
              <span
                key={i}
                className={`rounded-lg px-2 py-1 text-xs ${
                  isMissing
                    ? "bg-stone-100 text-stone-500 line-through"
                    : isExtra
                      ? "bg-red-50 text-red-700"
                      : "bg-amber-50 text-amber-900"
                }`}
                title={`${e.error_type ?? "听写"}: ${e.original} → ${e.correction}`}
              >
                {isMissing ? `漏: ${e.correction}` : isExtra ? `多: ${e.original}` : `${e.original} → ${e.correction}`}
              </span>
            );
          })}
        </div>
      )}
    </Card>
  );
}
