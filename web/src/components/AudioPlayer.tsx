"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Play, Square, RotateCcw, Gauge, Eye, EyeOff } from "lucide-react";
import { SelectableText } from "./SelectableText";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function resolveUrl(u: string): string {
  return /^https?:\/\//.test(u) ? u : `${API_BASE}${u}`;
}

/**
 * 听力播放器。
 *  1) 有录音 url → <audio> 播放
 *  2) 无录音 → Web Speech 朗读 transcript
 *  3) 有 transcript 时可「显示/隐藏原文」(默认隐藏,题干/选项仍为英文)
 */
export function AudioPlayer({
  src,
  transcript,
  allowTranscriptToggle = true,
}: {
  src?: string;
  transcript?: string;
  /** 提交后由外部 TranscriptPanel 展示时可关闭播放器内切换 */
  allowTranscriptToggle?: boolean;
}) {
  const url = src ? resolveUrl(src) : undefined;
  const usingTTS = !url && !!transcript;
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const utterRef = useRef<SpeechSynthesisUtterance | null>(null);
  const [speed, setSpeed] = useState(1);
  const [playing, setPlaying] = useState(false);
  const [ttsError, setTtsError] = useState("");
  const [showTranscript, setShowTranscript] = useState(false);

  useEffect(() => {
    setShowTranscript(false);
  }, [url, transcript]);

  useEffect(() => {
    if (audioRef.current) audioRef.current.playbackRate = speed;
  }, [speed, url]);

  useEffect(() => {
    if (typeof window === "undefined" || !window.speechSynthesis) return;
    const synth = window.speechSynthesis;
    const warm = () => synth.getVoices();
    warm();
    synth.addEventListener?.("voiceschanged", warm);
    return () => {
      synth.removeEventListener?.("voiceschanged", warm);
      try {
        synth.cancel();
      } catch {
        /* noop */
      }
    };
  }, [transcript, url]);

  const pickEnglishVoice = (): SpeechSynthesisVoice | null => {
    const vs = window.speechSynthesis.getVoices();
    return (
      vs.find((v) => /en[-_]US/i.test(v.lang)) ||
      vs.find((v) => /^en/i.test(v.lang)) ||
      null
    );
  };

  const speak = useCallback(
    (rate: number) => {
      if (typeof window === "undefined" || !window.speechSynthesis) {
        setTtsError("当前浏览器不支持语音朗读,请配置云端/本地录音");
        return;
      }
      if (!transcript) return;
      const synth = window.speechSynthesis;
      synth.cancel();
      const u = new SpeechSynthesisUtterance(transcript);
      u.lang = "en-US";
      u.rate = rate;
      const v = pickEnglishVoice();
      if (v) u.voice = v;
      u.onstart = () => {
        setPlaying(true);
        setTtsError("");
      };
      u.onend = () => setPlaying(false);
      u.onerror = () => {
        setPlaying(false);
        setTtsError("语音朗读失败,可改用云端/本地录音");
      };
      utterRef.current = u;
      synth.resume();
      synth.speak(u);
    },
    [transcript],
  );

  const startFromBeginning = () => {
    if (usingTTS) {
      speak(speed);
      return;
    }
    const a = audioRef.current;
    if (!a) return;
    a.currentTime = 0;
    a.playbackRate = speed;
    a.play().catch(() => setTtsError("音频播放失败,请检查录音地址或网络"));
  };

  const stop = () => {
    if (usingTTS) {
      window.speechSynthesis?.cancel();
      setPlaying(false);
      return;
    }
    audioRef.current?.pause();
  };

  const onPrimary = () => (playing ? stop() : startFromBeginning());

  const toggleSpeed = () => {
    const next = speed === 1 ? 0.75 : 1;
    setSpeed(next);
    if (usingTTS && playing) speak(next);
    else if (audioRef.current) audioRef.current.playbackRate = next;
  };

  const canToggleTranscript =
    allowTranscriptToggle && !!transcript && !!url;

  if (!url && !transcript) return null;

  return (
    <div className="rounded-2xl border border-sky-100 bg-sky-50 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={onPrimary}
          className="flex h-11 w-11 items-center justify-center rounded-full bg-sky-600 text-white transition-colors hover:bg-sky-700"
          aria-label={playing ? "停止" : "播放"}
        >
          {playing ? <Square className="h-5 w-5" /> : <Play className="h-5 w-5 translate-x-0.5" />}
        </button>
        <button
          type="button"
          onClick={startFromBeginning}
          className="flex items-center gap-1 rounded-xl border border-sky-200 bg-white px-3 py-2 text-sm font-medium text-sky-700 hover:bg-sky-100"
        >
          <RotateCcw className="h-4 w-4" />
          重听
        </button>
        <button
          type="button"
          onClick={toggleSpeed}
          className={`flex items-center gap-1 rounded-xl border px-3 py-2 text-sm font-medium transition-colors ${
            speed === 1
              ? "border-sky-200 bg-white text-sky-700 hover:bg-sky-100"
              : "border-sky-600 bg-sky-600 text-white"
          }`}
        >
          <Gauge className="h-4 w-4" />
          {speed === 1 ? "正常" : "慢速 0.75×"}
        </button>
        {canToggleTranscript && (
          <button
            type="button"
            onClick={() => setShowTranscript((v) => !v)}
            className={`flex items-center gap-1 rounded-xl border px-3 py-2 text-sm font-medium transition-colors ${
              showTranscript
                ? "border-sky-600 bg-sky-600 text-white"
                : "border-sky-200 bg-white text-sky-700 hover:bg-sky-100"
            }`}
          >
            {showTranscript ? (
              <>
                <EyeOff className="h-4 w-4" />
                隐藏原文
              </>
            ) : (
              <>
                <Eye className="h-4 w-4" />
                显示原文
              </>
            )}
          </button>
        )}
      </div>
      <p className="mt-2 text-xs text-sky-700/70">
        听录音作答,可重听或放慢
        {canToggleTranscript ? " · 需要时可查看听力原文" : ""}
        {usingTTS ? "(当前为浏览器朗读,接入云端后音质更佳)" : ""}
      </p>
      {ttsError && <p className="mt-1 text-xs text-red-600">{ttsError}</p>}
      {showTranscript && transcript && (
        <div className="mt-3 rounded-xl border border-sky-200/80 bg-white/90 p-3">
          <p className="mb-1 text-xs font-medium text-sky-800/60">听力原文</p>
          <div className="text-sm leading-relaxed text-stone-800">
            <SelectableText text={transcript} source="listening" />
          </div>
          <p className="mt-2 text-xs text-stone-400">点击单词可查释义</p>
        </div>
      )}
      {url && (
        <audio
          ref={audioRef}
          src={url}
          preload="auto"
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => setPlaying(false)}
        />
      )}
    </div>
  );
}
