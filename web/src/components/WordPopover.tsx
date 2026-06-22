"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Star, Volume2, X } from "lucide-react";
import { api, WordLookup } from "@/lib/api";
import { Button } from "./Button";

export function WordPopover({
  word,
  anchorRect,
  onClose,
  source,
  context,
}: {
  word: string;
  anchorRect: DOMRect | null;
  onClose: () => void;
  source?: string;
  context?: string;
}) {
  const [data, setData] = useState<WordLookup | null>(null);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setLoading(true);
    setError("");
    setSaved(false);
    api
      .lookupWord(word)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "查词失败"))
      .finally(() => setLoading(false));
  }, [word]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const save = async () => {
    try {
      await api.addToWordbook(word, source, context);
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "收藏失败");
    }
  };

  const playAudio = () => {
    if (data?.audio_url) {
      new Audio(data.audio_url).play().catch(() => {});
    } else {
      window.speechSynthesis?.cancel();
      const u = new SpeechSynthesisUtterance(word);
      u.lang = "en-US";
      window.speechSynthesis?.speak(u);
    }
  };

  const style: React.CSSProperties = anchorRect
    ? {
        position: "fixed",
        top: Math.min(anchorRect.bottom + 8, window.innerHeight - 220),
        left: Math.min(Math.max(8, anchorRect.left), window.innerWidth - 280),
        zIndex: 50,
        width: 272,
      }
    : { position: "relative", width: "100%" };

  return (
    <div
      ref={ref}
      style={style}
      className="rounded-2xl border border-stone-200 bg-white p-4 shadow-lg"
      role="dialog"
      aria-label={`${word} 释义`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-lg font-semibold text-stone-900">{word}</p>
          {data?.phonetic && (
            <p className="text-sm text-stone-500">{data.phonetic}</p>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg p-1 text-stone-400 hover:bg-stone-100"
          aria-label="关闭"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {loading && <p className="mt-3 text-sm text-stone-500">查询中…</p>}
      {error && !loading && <p className="mt-3 text-sm text-red-600">{error}</p>}
      {data && !loading && (
        <>
          {data.pos && (
            <span className="mt-2 inline-block rounded-full bg-iris-50 px-2 py-0.5 text-xs text-iris-700">
              {data.pos}
            </span>
          )}
          <p className="mt-2 text-sm leading-relaxed text-stone-700">{data.definition}</p>
          {data.example && (
            <p className="mt-2 text-xs italic text-stone-500">{data.example}</p>
          )}
          <div className="mt-4 flex gap-2">
            <Button variant="secondary" className="flex-1 text-sm" onClick={playAudio}>
              <Volume2 className="mr-1 inline h-4 w-4" />
              发音
            </Button>
            <Button
              variant="secondary"
              className="flex-1 text-sm"
              onClick={save}
              disabled={saved}
            >
              <Star className={`mr-1 inline h-4 w-4 ${saved ? "fill-amber-400 text-amber-500" : ""}`} />
              {saved ? "已收藏" : "生词本"}
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
