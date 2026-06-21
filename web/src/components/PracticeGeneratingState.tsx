"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { Card } from "./Card";

const MESSAGES = [
  "Iris 正在为你挑题…",
  "根据你的水平调整难度…",
  "准备最适合你的练习…",
];

export function PracticeGeneratingState({ onCancel }: { onCancel?: () => void }) {
  const [msgIdx, setMsgIdx] = useState(0);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const rotate = setInterval(() => setMsgIdx((i) => (i + 1) % MESSAGES.length), 4000);
    const timer = setTimeout(() => setSlow(true), 30000);
    return () => {
      clearInterval(rotate);
      clearTimeout(timer);
    };
  }, []);

  return (
    <div className="mt-8 space-y-6 animate-pulse">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-iris-600 text-white">
          <Sparkles className="h-5 w-5 animate-pulse" />
        </div>
        <div>
          <p className="font-medium text-stone-800">{MESSAGES[msgIdx]}</p>
          {slow && <p className="text-sm text-stone-500">稍等，网络较慢…</p>}
        </div>
      </div>
      <div className="h-2 rounded-full bg-stone-200" />
      <Card>
        <div className="h-4 w-24 rounded bg-stone-200" />
        <div className="mt-4 h-6 w-full rounded bg-stone-200" />
        <div className="mt-2 h-6 w-3/4 rounded bg-stone-200" />
      </Card>
      {[1, 2, 3, 4].map((i) => (
        <div key={i} className="h-16 rounded-xl bg-stone-200" />
      ))}
      {slow && onCancel && (
        <button
          type="button"
          onClick={onCancel}
          className="text-sm text-stone-500 hover:text-stone-800"
        >
          取消
        </button>
      )}
    </div>
  );
}
