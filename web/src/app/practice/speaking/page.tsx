"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { ChatBubble } from "@/components/ChatBubble";
import { CorrectionCard } from "@/components/CorrectionCard";
import { LiveTranscriptPanel } from "@/components/LiveTranscriptPanel";
import { MicButton } from "@/components/MicButton";
import { MicEnvironmentBanner } from "@/components/MicEnvironmentBanner";
import { useAuth } from "@/lib/auth";
import { api, SpeakingPrompt } from "@/lib/api";
import {
  AudioRecorder,
  browserSTTSupported,
  getMicDiagnostics,
  probeMicAccess,
  playEnglish,
  startBrowserRecognition,
  stopSpeaking,
  warmSpeechSynthesis,
} from "@/lib/speech";
import { loadUserPrefs, MIC_PRIVACY_TEXT, saveUserPrefs } from "@/lib/userPrefs";

type Turn = {
  role: "user" | "assistant";
  content: string;
  correction?: { original: string; better: string; note_zh: string };
};

export default function SpeakingPracticePage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [prompts, setPrompts] = useState<SpeakingPrompt[]>([]);
  const [promptIdx, setPromptIdx] = useState(0);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [heardText, setHeardText] = useState("");
  const [spokenText, setSpokenText] = useState("");
  const [translation, setTranslation] = useState("");
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState("");
  const [prefs, setPrefs] = useState(loadUserPrefs());
  const [showConsent, setShowConsent] = useState(false);
  const [sttServer, setSttServer] = useState(false);
  const [ttsServer, setTtsServer] = useState(false);
  const stopRecRef = useRef<(() => void) | null>(null);
  const recorderRef = useRef<AudioRecorder | null>(null);
  const spokenRef = useRef("");

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    warmSpeechSynthesis();
  }, []);

  useEffect(() => {
    if (!user) return;
    api.speakingPrompts().then(setPrompts).catch(() => {});
    api
      .speechCapabilities()
      .then((c) => {
        setSttServer(c.stt_server);
        setTtsServer(c.tts_server);
      })
      .catch(() => {});
    const p = loadUserPrefs();
    setPrefs(p);
    if (!p.micConsented || !p.micBrowserGranted) setShowConsent(true);
  }, [user]);

  const currentPrompt = prompts[promptIdx];

  const initSession = useCallback((p: SpeakingPrompt) => {
    setTurns([{ role: "assistant", content: p.prompt_en }]);
    setHeardText("");
    setSpokenText("");
    spokenRef.current = "";
    setTranslation("");
  }, []);

  useEffect(() => {
    if (currentPrompt) initSession(currentPrompt);
  }, [currentPrompt, initSession]);

  const toggleTranscript = () => {
    const next = saveUserPrefs({ showTranscript: !prefs.showTranscript });
    setPrefs(next);
  };

  const playIris = async (text: string) => {
    setSpeaking(true);
    setError("");
    if (prefs.showTranscript) {
      setHeardText(text);
      if (prefs.showTranslation) {
        api.translate(text).then((r) => setTranslation(r.translation)).catch(() => setTranslation(""));
      } else {
        setTranslation("");
      }
    }
    try {
      await playEnglish(text, 1, ttsServer);
    } catch (e) {
      setError(e instanceof Error ? e.message : "朗读失败");
    } finally {
      setSpeaking(false);
    }
  };

  const acceptMic = async () => {
    setError("");
    const result = await probeMicAccess();
    if (result.ok) {
      setPrefs(saveUserPrefs({ micConsented: true, micBrowserGranted: true }));
      setShowConsent(false);
    } else {
      setError(result.message);
    }
  };

  const startRecording = async () => {
    if (!prefs.micConsented || !prefs.micBrowserGranted) {
      setShowConsent(true);
      return;
    }
    setError("");
    setSpokenText("");
    spokenRef.current = "";
    recorderRef.current = new AudioRecorder();
    try {
      await recorderRef.current.start();
      setRecording(true);
      saveUserPrefs({ micBrowserGranted: true });
      if (browserSTTSupported()) {
        stopRecRef.current = startBrowserRecognition(
          (r) => {
            spokenRef.current = r.text;
            if (prefs.showTranscript) setSpokenText(r.text);
          },
          (msg) => setError(msg),
        );
      }
    } catch (e) {
      recorderRef.current = null;
      setRecording(false);
      setError(e instanceof Error ? e.message : "无法访问麦克风");
    }
  };

  const stopRecording = async () => {
    stopRecRef.current?.();
    stopRecRef.current = null;
    const rec = recorderRef.current;
    recorderRef.current = null;
    setRecording(false);
    if (!rec) return;

    setBusy(true);
    try {
      const blob = await rec.stop();
      let text = spokenRef.current.trim() || spokenText.trim();
      if (!text && blob.size > 0) {
        try {
          const tr = await api.transcribe(blob);
          text = tr.text;
          if (prefs.showTranscript) setSpokenText(text);
        } catch {
          if (!sttServer && !browserSTTSupported()) {
            throw new Error("无法转写：请启用浏览器语音识别或配置 Voicebox/Whisper");
          }
        }
      }
      if (!text) {
        setError("未识别到语音，请再试一次");
        return;
      }
      await sendUserMessage(text);
    } catch (e) {
      setError(e instanceof Error ? e.message : "提交失败");
    } finally {
      setBusy(false);
    }
  };

  const sendUserMessage = async (text: string) => {
    const history = turns.map((t) => ({ role: t.role, content: t.content }));
    setTurns((t) => [...t, { role: "user", content: text }]);
    setBusy(true);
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
      stopSpeaking();
      await playIris(last.content);
    } catch {
      setError("对话失败，请重试");
    } finally {
      setBusy(false);
    }
  };

  const onMicClick = () => {
    if (recording) stopRecording();
    else startRecording();
  };

  const onTextSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const text = String(fd.get("text") || "").trim();
    if (!text || busy) return;
    (e.target as HTMLFormElement).reset();
    if (prefs.showTranscript) setSpokenText(text);
    await sendUserMessage(text);
  };

  if (loading || !user) return null;

  return (
    <AppShell>
      <Link href="/practice" className="text-sm text-iris-600 hover:underline">
        ← 返回练习 Hub
      </Link>
      <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">口语练习</h1>
          <p className="mt-1 text-sm text-stone-500">听 Iris 引导 → 用麦克风回答 → 即时纠错</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={toggleTranscript}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              prefs.showTranscript
                ? "bg-iris-100 text-iris-800"
                : "bg-stone-100 text-stone-600"
            }`}
          >
            转述 {prefs.showTranscript ? "开" : "关"}
          </button>
          <Link href="/settings" className="rounded-lg bg-stone-100 px-3 py-1.5 text-xs text-stone-600">
            设置
          </Link>
        </div>
      </div>

      <MicEnvironmentBanner className="mt-4" />

      {prompts.length > 1 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {prompts.map((p, i) => (
            <button
              key={p.id}
              type="button"
              onClick={() => setPromptIdx(i)}
              className={`rounded-xl px-3 py-1.5 text-xs ${
                i === promptIdx ? "bg-iris-600 text-white" : "bg-white border border-stone-200"
              }`}
            >
              {p.title_zh}
            </button>
          ))}
        </div>
      )}

      {currentPrompt && (
        <div className="mt-6 rounded-2xl border border-amber-100 bg-amber-50 p-4">
          <p className="text-xs text-amber-700">{currentPrompt.title_zh}</p>
          <p className="mt-2 text-stone-800">{currentPrompt.prompt_en}</p>
          <button
            type="button"
            disabled={speaking}
            onClick={() => playIris(currentPrompt.prompt_en)}
            className="mt-3 flex items-center gap-2 text-sm font-medium text-iris-700"
          >
            {speaking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Volume2 className="h-4 w-4" />}
            听 Iris 说
          </button>
        </div>
      )}

      {prefs.showTranscript && (
        <div className="mt-4">
          <LiveTranscriptPanel heard={heardText} spoken={spokenText} translation={translation} />
        </div>
      )}

      <div className="mt-6 space-y-4">
        {turns.map((t, i) => (
          <div key={i}>
            <ChatBubble role={t.role} content={t.content} />
            {t.role === "assistant" && (
              <button
                type="button"
                className="mt-1 text-xs text-iris-600"
                onClick={() => playIris(t.content)}
              >
                再听一遍
              </button>
            )}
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
      </div>

      {error && (
        <div className="mt-4 space-y-2">
          <p className="text-sm text-red-600">{error}</p>
          <Link href="/settings" className="text-sm text-iris-600 hover:underline">
            前往设置授权麦克风 →
          </Link>
        </div>
      )}

      <div className="mt-8 flex flex-col items-center gap-4 border-t border-stone-200 pt-6">
        <MicButton recording={recording} disabled={busy} onClick={onMicClick} />
        <p className="text-xs text-stone-400">
          {sttServer ? "服务端 STT 可用" : browserSTTSupported() ? "浏览器语音识别" : "建议配置 Voicebox 或启用 Chrome 语音识别"}
        </p>
        <form onSubmit={onTextSubmit} className="flex w-full max-w-md gap-2">
          <input
            name="text"
            placeholder="或输入英文…"
            disabled={busy || recording}
            className="flex-1 rounded-xl border border-stone-200 px-3 py-2 text-sm"
          />
          <Button type="submit" disabled={busy || recording}>
            发送
          </Button>
        </form>
        <Link href="/practice/pronunciation" className="text-sm text-iris-600 hover:underline">
          去发音实验室 →
        </Link>
      </div>

      {showConsent && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 p-4 sm:items-center">
          <div className="max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-semibold">麦克风使用说明</h2>
            <p className="mt-3 text-sm text-stone-600">{MIC_PRIVACY_TEXT}</p>
            {error && (
              <>
                <p className="mt-3 whitespace-pre-line text-sm text-red-600">{error}</p>
                <details className="mt-2 rounded-lg border border-stone-200 bg-stone-50 p-2 text-xs text-stone-600">
                  <summary className="cursor-pointer select-none">浏览器诊断信息</summary>
                  <pre className="mt-2 overflow-auto whitespace-pre-wrap break-all">
{(() => {
  const d = getMicDiagnostics();
  return `URL:              ${d.url}
浏览器:           ${d.userAgentBrief}
isSecureContext:  ${d.isSecureContext}
mediaDevices:     ${d.hasMediaDevices}
getUserMedia:     ${d.hasGetUserMedia}
inIframe:         ${d.inIframe}`;
})()}
                  </pre>
                </details>
              </>
            )}
            <div className="mt-6 flex gap-3">
              <Button variant="secondary" onClick={() => router.push("/practice")}>
                暂不使用
              </Button>
              <Button className="flex-1" onClick={acceptMic}>
                同意并授权麦克风
              </Button>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
