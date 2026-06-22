import { GradeResult } from "@/lib/api";
import { Card } from "./Card";

export function FeedbackPanel({ result }: { result: GradeResult }) {
  // 主观题(写作):is_correct 为 null,用分数 + 建议展示,不判"对/错"。
  const subjective = result.is_correct === null || result.is_correct === undefined;

  if (subjective) {
    const pct = Math.round((result.score ?? 0) * 100);
    const good = pct >= 60;
    return (
      <Card className={good ? "border-emerald-200 bg-emerald-50/50" : "border-amber-200 bg-amber-50/50"}>
        <div className="flex items-center justify-between">
          <p className={`font-medium ${good ? "text-emerald-700" : "text-amber-700"}`}>
            写作评分
          </p>
          <span className={`text-2xl font-semibold ${good ? "text-emerald-700" : "text-amber-700"}`}>
            {pct}
            <span className="text-sm text-stone-400"> / 100</span>
          </span>
        </div>
        {result.comment_zh && <p className="mt-2 text-sm text-stone-600">{result.comment_zh}</p>}
        {result.key_words && result.key_words.length > 0 && (
          <div className="mt-4">
            <p className="mb-2 text-xs font-medium uppercase tracking-wide text-stone-400">
              本题词汇
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {result.key_words.map((kw, i) => (
                <div key={i} className="rounded-lg bg-white/80 p-3 text-sm">
                  <p className="font-medium text-stone-800">
                    {kw.word}
                    {kw.pos && (
                      <span className="ml-2 text-xs font-normal text-stone-400">{kw.pos}</span>
                    )}
                  </p>
                  <p className="mt-1 text-stone-600">{kw.definition}</p>
                  {kw.example && (
                    <p className="mt-1 text-xs italic text-stone-500">{kw.example}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        {result.errors.length > 0 && (
          <p className="mt-4 mb-1 text-xs font-medium uppercase tracking-wide text-stone-400">
            修改建议
          </p>
        )}
        {result.errors.map((e, i) => (
          <div key={i} className="mt-2 rounded-lg bg-white/80 p-3 text-sm">
            <p className="text-stone-800">
              <span className="text-red-600">{e.original}</span>
              {" → "}
              <span className="font-medium text-emerald-700">{e.correction}</span>
            </p>
            {e.note_zh && <p className="mt-1 text-stone-500">{e.note_zh}</p>}
          </div>
        ))}
      </Card>
    );
  }

  const ok = result.is_correct;
  return (
    <Card className={ok ? "border-emerald-200 bg-emerald-50/50" : "border-red-200 bg-red-50/50"}>
      <p className={`font-medium ${ok ? "text-emerald-700" : "text-red-700"}`}>
        {ok ? "✓ 答对了" : "✗ 答错了"}
      </p>
      <p className="mt-2 text-sm text-stone-600">{result.comment_zh}</p>
      {!ok &&
        result.errors.map((e, i) => (
          <div key={i} className="mt-3 rounded-lg bg-white/80 p-3 text-sm">
            <p className="text-stone-800">
              <span className="line-through text-red-600">{e.original}</span>
              {" → "}
              <span className="font-medium text-emerald-700">{e.correction}</span>
            </p>
            {e.note_zh && <p className="mt-1 text-stone-500">{e.note_zh}</p>}
          </div>
        ))}
    </Card>
  );
}
