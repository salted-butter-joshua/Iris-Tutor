"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { LiveTranscriptPanel } from "@/components/LiveTranscriptPanel";
import { MicButton } from "@/components/MicButton";
import { MicEnvironmentBanner } from "@/components/MicEnvironmentBanner";
import { useAuth } from "@/lib/auth";
import { api, PronunciationResult } from "@/lib/api";
import {
  AudioRecorder,
  browserSTTSupported,
  browserTTSSupported,
  getMicDiagnostics,
  playEnglish,
  probeMicAccess,
  warmSpeechSynthesis,
} from "@/lib/speech";
import { loadUserPrefs, MIC_PRIVACY_TEXT, saveUserPrefs } from "@/lib/userPrefs";

const SENTENCES = [
  { id: "s1", en: "The quick brown fox jumps over the lazy dog.", zh: "敏捷的棕色狐狸跳过懒狗。" },
  { id: "s2", en: "She sells seashells by the seashore.", zh: "她在海边卖贝壳。" },
  { id: "s3", en: "Practice makes perfect.", zh: "熟能生巧。" },
  { id: "s4", en: "Could you please speak a little more slowly?", zh: "你能说慢一点吗？" },
  { id: "s5", en: "I would like to improve my pronunciation.", zh: "我想改善我的发音。" },
];

function scoreColor(score: number): string {
  if (score >= 80) return "text-emerald-600";
  if (score >= 60) return "text-amber-600";
  return "text-red-600";
}

export default function PronunciationPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [idx, setIdx] = useState(0);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [result, setResult] = useState<PronunciationResult | null>(null);
  const [error, setError] = useState("");
  const [prefs, setPrefs] = useState(loadUserPrefs());
  const [showConsent, setShowConsent] = useState(false);
  const [pronServer, setPronServer] = useState(false);
  const [ttsServer, setTtsServer] = useState(false);
  const recorderRef = useRef<AudioRecorder | null>(null);

  const sentence = SENTENCES[idx];

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    warmSpeechSynthesis();
  }, []);

  useEffect(() => {
    if (!user) return;
    api
      .speechCapabilities()
      .then((c) => {
        setPronServer(c.pronunciation_server);
        setTtsServer(c.tts_server);
      })
      .catch(() => {});
    const p = loadUserPrefs();
    setPrefs(p);
    if (!p.micConsented || !p.micBrowserGranted) setShowConsent(true);
  }, [user]);

  const playReference = async () => {
    setSpeaking(true);
    setError("");
    try {
      await playEnglish(sentence.en, 0.85, ttsServer);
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

  const toggleTranscript = () => {
    setPrefs(saveUserPrefs({ showTranscript: !prefs.showTranscript }));
  };

  const onMic = async () => {
    if (!prefs.micConsented || !prefs.micBrowserGranted) {
      setShowConsent(true);
      return;
    }
    if (recording) {
      const rec = recorderRef.current;
      recorderRef.current = null;
      setRecording(false);
      if (!rec) return;
      setBusy(true);
      setError("");
      setResult(null);
      try {
        const blob = await rec.stop();
        const res = await api.pronounce(blob, sentence.en);
        setResult(res);
      } catch (e) {
        setError(e instanceof Error ? e.message : "评分失败");
      } finally {
        setBusy(false);
      }
      return;
    }
    setResult(null);
    setError("");
    recorderRef.current = new AudioRecorder();
    try {
      await recorderRef.current.start();
      setRecording(true);
      saveUserPrefs({ micBrowserGranted: true });
    } catch (e) {
      recorderRef.current = null;
      setError(e instanceof Error ? e.message : "无法访问麦克风");
    }
  };

  if (loading || !user) return null;

  return (
    <AppShell>
      <Link href="/practice" className="text-sm text-iris-600 hover:underline">
        ← 返回练习 Hub
      </Link>
      <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">发音实验室</h1>
          <p className="mt-1 text-sm text-stone-500">跟读标准句，获得词级发音反馈</p>
        </div>
        <button
          type="button"
          onClick={toggleTranscript}
          className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
            prefs.showTranscript ? "bg-iris-100 text-iris-800" : "bg-stone-100 text-stone-600"
          }`}
        >
          转述 {prefs.showTranscript ? "开" : "关"}
        </button>
      </div>

      <MicEnvironmentBanner className="mt-4" />

      <div className="mt-4 flex flex-wrap gap-2">
        {SENTENCES.map((s, i) => (
          <button
            key={s.id}
            type="button"
            onClick={() => {
              setIdx(i);
              setResult(null);
            }}
            className={`rounded-xl px-3 py-1.5 text-xs ${
              i === idx ? "bg-iris-600 text-white" : "border border-stone-200 bg-white"
            }`}
          >
            {i + 1}
          </button>
        ))}
      </div>

      <div className="mt-6 rounded-2xl border border-violet-100 bg-violet-50 p-5">
        <p className="text-lg font-medium text-stone-900">{sentence.en}</p>
        <p className="mt-2 text-sm text-stone-500">{sentence.zh}</p>
        <button
          type="button"
          disabled={speaking}
          onClick={playReference}
          className="mt-4 flex items-center gap-2 text-sm font-medium text-violet-700"
        >
          {speaking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Volume2 className="h-4 w-4" />}
          带读
        </button>
      </div>

      {prefs.showTranscript && (
        <div className="mt-4">
          <LiveTranscriptPanel
            heard={sentence.en}
            spoken={result?.transcript}
          />
        </div>
      )}

      <div className="mt-8 flex flex-col items-center gap-3">
        <MicButton
          recording={recording}
          disabled={busy}
          onClick={onMic}
          label={recording ? "点击结束跟读" : "开始跟读"}
        />
        <p className="text-xs text-stone-400">
          带读: {ttsServer ? "云端/Kokoro TTS" : browserTTSSupported() ? "浏览器朗读" : "不可用"}
          {" · "}
          {pronServer
            ? "评分: Echoic / 启发式"
            : browserSTTSupported()
              ? "评分: STT 对齐"
              : "评分: 请配置 Echoic 或 Whisper"}
        </p>
      </div>

      {busy && <p className="mt-4 text-center text-sm text-stone-500">评分中…</p>}
      {error && (
        <div className="mt-4 space-y-2">
          <p className="text-sm text-red-600">{error}</p>
          <Link href="/settings" className="text-sm text-iris-600 hover:underline">
            前往设置授权麦克风 →
          </Link>
        </div>
      )}

      {result && (
        <div className="mt-6 space-y-4 rounded-2xl border border-stone-200 bg-white p-5">
          <div className="flex items-baseline justify-between">
            <span className="text-sm text-stone-500">综合得分</span>
            <span className={`text-3xl font-bold ${scoreColor(result.overall)}`}>
              {result.overall.toFixed(0)}
            </span>
          </div>
          <p className="text-xs text-stone-400">引擎: {result.provider}</p>
          {result.transcript && (
            <p className="text-sm text-stone-600">
              识别: <span className="font-medium">{result.transcript}</span>
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            {result.words.map((w) => (
              <span
                key={w.word + w.issue}
                className={`rounded-lg px-2 py-1 text-xs ${
                  w.issue === "ok"
                    ? "bg-emerald-50 text-emerald-800"
                    : w.issue === "missing"
                      ? "bg-stone-100 text-stone-500 line-through"
                      : "bg-red-50 text-red-700"
                }`}
                title={`${w.score.toFixed(0)} · ${w.issue}`}
              >
                {w.word}
              </span>
            ))}
          </div>
          <Button variant="secondary" onClick={() => setResult(null)}>
            再练一次
          </Button>
        </div>
      )}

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
