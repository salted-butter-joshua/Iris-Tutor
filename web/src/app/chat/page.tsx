"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Send } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ChatBubble } from "@/components/ChatBubble";
import { CorrectionCard } from "@/components/CorrectionCard";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";

type Turn = {
  role: "user" | "assistant";
  content: string;
  correction?: { original: string; better: string; note_zh: string };
};

export default function ChatPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [turns, setTurns] = useState<Turn[]>([
    { role: "assistant", content: "Hi! Tell me about your day." },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, busy]);

  const send = async (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    const history = turns.map((t) => ({ role: t.role, content: t.content }));
    setTurns((t) => [...t, { role: "user", content: text }]);
    try {
      const res = await api.chat(text, history);
      const last = res.history[res.history.length - 1];
      setTurns((t) => [
        ...t,
        {
          role: "assistant",
          content: last.content,
          correction: res.correction || undefined,
        },
      ]);
    } catch {
      setTurns((t) => [
        ...t,
        { role: "assistant", content: "Sorry, something went wrong. Try again?" },
      ]);
    } finally {
      setBusy(false);
    }
  };

  if (loading || !user) return null;

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold tracking-tight">和 Iris 对话</h1>
      <p className="mt-1 text-sm text-stone-500">用英文聊天，自然纠错</p>

      <div className="mt-6 flex h-[calc(100vh-220px)] flex-col lg:h-[calc(100vh-180px)]">
        <div className="flex-1 space-y-4 overflow-y-auto pb-4">
          {turns.map((t, i) => (
            <div key={i}>
              <ChatBubble role={t.role} content={t.content} />
              {t.correction && (
                <div className="mt-2">
                  <CorrectionCard
                    original={t.correction.original}
                    better={t.correction.better}
                    note={t.correction.note_zh}
                  />
                </div>
              )}
            </div>
          ))}
          {busy && <p className="text-sm text-stone-400">Iris 正在输入…</p>}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={send} className="flex gap-2 border-t border-stone-200 pt-4">
          <input
            className="flex-1 rounded-xl border border-stone-200 px-4 py-3 text-sm focus:border-iris-500 focus:outline-none focus:ring-2 focus:ring-iris-500/20"
            placeholder="Say something in English…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={busy}
          />
          <button
            type="submit"
            disabled={busy || !input.trim()}
            className="flex h-12 w-12 items-center justify-center rounded-xl bg-iris-600 text-white disabled:opacity-50"
          >
            <Send className="h-5 w-5" />
          </button>
        </form>
      </div>
    </AppShell>
  );
}
