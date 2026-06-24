/** 浏览器端语音：TTS 朗读、Web Speech STT、MediaRecorder 录音。 */

import { api } from "./api";

export type RecognitionResult = {
  text: string;
  final: boolean;
  provider: "browser" | "server";
};

interface BrowserSpeechRecognition extends EventTarget {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((ev: { resultIndex: number; results: { length: number; [i: number]: { isFinal: boolean; [j: number]: { transcript: string } } } }) => void) | null;
  onerror: (() => void) | null;
  start(): void;
  stop(): void;
}

type SpeechRecognitionCtor = new () => BrowserSpeechRecognition;

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function resolveAudioUrl(u: string): string {
  return /^https?:\/\//.test(u) ? u : `${API_BASE}${u}`;
}

function getSpeechRecognition(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as Window & {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return w.SpeechRecognition || w.webkitSpeechRecognition || null;
}

export function browserSTTSupported(): boolean {
  return !!getSpeechRecognition();
}

export function browserTTSSupported(): boolean {
  return typeof window !== "undefined" && !!window.speechSynthesis;
}

/** 预加载语音列表，缓解 Chrome/Edge 首次朗读无声。 */
export function warmSpeechSynthesis(): void {
  if (typeof window === "undefined" || !window.speechSynthesis) return;
  const synth = window.speechSynthesis;
  const warm = () => synth.getVoices();
  warm();
  synth.addEventListener?.("voiceschanged", warm);
}

function waitForVoices(timeoutMs = 2500): Promise<SpeechSynthesisVoice[]> {
  return new Promise((resolve) => {
    if (typeof window === "undefined" || !window.speechSynthesis) {
      resolve([]);
      return;
    }
    const synth = window.speechSynthesis;
    const existing = synth.getVoices();
    if (existing.length > 0) {
      resolve(existing);
      return;
    }
    const timer = window.setTimeout(() => resolve(synth.getVoices()), timeoutMs);
    const onVoices = () => {
      const vs = synth.getVoices();
      if (vs.length > 0) {
        window.clearTimeout(timer);
        synth.removeEventListener("voiceschanged", onVoices);
        resolve(vs);
      }
    };
    synth.addEventListener("voiceschanged", onVoices);
    synth.getVoices();
  });
}

export function pickEnglishVoice(): SpeechSynthesisVoice | null {
  if (typeof window === "undefined" || !window.speechSynthesis) return null;
  const vs = window.speechSynthesis.getVoices();
  return (
    vs.find((v) => /en[-_]US/i.test(v.lang)) ||
    vs.find((v) => /^en/i.test(v.lang)) ||
    null
  );
}

function playAudioUrl(url: string, rate = 1): Promise<void> {
  return new Promise((resolve, reject) => {
    const audio = new Audio(resolveAudioUrl(url));
    audio.playbackRate = rate;
    audio.onended = () => resolve();
    audio.onerror = () => reject(new Error("音频播放失败"));
    audio.play().catch(() => reject(new Error("音频播放失败")));
  });
}

/** 朗读英文；返回 Promise 在读完或出错时 resolve/reject。 */
export function speakEnglish(text: string, rate = 1): Promise<void> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined" || !window.speechSynthesis) {
      reject(new Error("浏览器不支持语音朗读"));
      return;
    }
    const synth = window.speechSynthesis;
    synth.cancel();

    void waitForVoices().then(() => {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-US";
      u.rate = rate;
      const voice = pickEnglishVoice();
      if (voice) u.voice = voice;

      let started = false;
      let settled = false;
      const settle = (fn: () => void) => {
        if (settled) return;
        settled = true;
        window.clearTimeout(startTimer);
        window.clearTimeout(failTimer);
        fn();
      };

      const startTimer = window.setTimeout(() => {
        if (!started) synth.resume();
      }, 120);

      const failTimer = window.setTimeout(() => {
        if (!started) settle(() => reject(new Error("朗读未启动，请重试或检查浏览器语音设置")));
      }, 8000);

      u.onstart = () => {
        started = true;
      };
      u.onend = () => settle(resolve);
      u.onerror = (ev) => {
        const code = (ev as SpeechSynthesisErrorEvent).error;
        if (code === "interrupted" || code === "canceled") return;
        settle(() => reject(new Error("朗读失败")));
      };

      synth.resume();
      // Chrome/Edge：cancel 后需短暂延迟再 speak，否则常无声
      window.setTimeout(() => synth.speak(u), 60);
    });
  });
}

/**
 * 带读：优先服务端 TTS（Kokoro/MiniMax），失败则浏览器朗读。
 * 返回实际使用的引擎，便于 UI 提示。
 */
export async function playEnglish(
  text: string,
  rate = 1,
  ttsServer = false,
): Promise<"server" | "browser"> {
  if (ttsServer) {
    try {
      const res = await api.speak(text, rate);
      await playAudioUrl(res.url, rate);
      return "server";
    } catch {
      /* 降级浏览器 */
    }
  }
  await speakEnglish(text, rate);
  return "browser";
}

export function stopSpeaking(): void {
  window.speechSynthesis?.cancel();
}

/** 连续识别用户口语，返回 cleanup 函数。 */
export function startBrowserRecognition(
  onResult: (r: RecognitionResult) => void,
  onError?: (msg: string) => void,
  language = "en-US",
): () => void {
  const Ctor = getSpeechRecognition();
  if (!Ctor) {
    onError?.("当前浏览器不支持语音识别，将尝试服务端转写");
    return () => {};
  }
  const rec = new Ctor();
  rec.lang = language;
  rec.interimResults = true;
  rec.continuous = true;
  rec.onresult = (ev) => {
    let interim = "";
    let final = "";
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const t = ev.results[i][0].transcript;
      if (ev.results[i].isFinal) final += t;
      else interim += t;
    }
    const text = (final || interim).trim();
    if (text) onResult({ text, final: !!final, provider: "browser" });
  };
  rec.onerror = () => onError?.("语音识别中断");
  rec.start();
  return () => {
    try {
      rec.stop();
    } catch {
      /* noop */
    }
  };
}

/** MediaRecorder 封装 —— 用于上传服务端 STT / 发音评分。 */
export class AudioRecorder {
  private chunks: BlobPart[] = [];
  private recorder: MediaRecorder | null = null;
  private stream: MediaStream | null = null;

  async start(): Promise<void> {
    this.stream = await requestMicStream();
    this.chunks = [];
    const mime = pickRecorderMime();
    try {
      this.recorder = mime
        ? new MediaRecorder(this.stream, { mimeType: mime })
        : new MediaRecorder(this.stream);
    } catch {
      this.recorder = new MediaRecorder(this.stream);
    }
    this.recorder.ondataavailable = (e) => {
      if (e.data.size > 0) this.chunks.push(e.data);
    };
    this.recorder.start(250);
  }

  async stop(): Promise<Blob> {
    const rec = this.recorder;
    if (!rec) return new Blob();
    await new Promise<void>((resolve) => {
      rec.onstop = () => resolve();
      rec.stop();
    });
    this.stream?.getTracks().forEach((t) => t.stop());
    this.stream = null;
    this.recorder = null;
    const type = rec.mimeType || "audio/webm";
    return new Blob(this.chunks, { type });
  }
}

function pickRecorderMime(): string | undefined {
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  for (const mime of candidates) {
    if (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(mime)) return mime;
  }
  return undefined;
}

/** 浏览器是否允许调用 getUserMedia（HTTPS / localhost）。 */
export type MicBlockReason = "ok" | "insecure" | "unsupported";

export type MicDiagnostics = {
  url: string;
  host: string;
  protocol: string;
  isSecureContext: boolean;
  hasMediaDevices: boolean;
  hasGetUserMedia: boolean;
  inIframe: boolean;
  userAgentBrief: string;
};

/** 抓取浏览器真实状态,方便用户/我们快速定位"为什么不能录音"。 */
export function getMicDiagnostics(): MicDiagnostics {
  if (typeof window === "undefined") {
    return {
      url: "", host: "", protocol: "",
      isSecureContext: false, hasMediaDevices: false, hasGetUserMedia: false,
      inIframe: false, userAgentBrief: "",
    };
  }
  const ua = navigator.userAgent;
  let brief = "Unknown";
  if (/Edg\//.test(ua)) brief = "Edge";
  else if (/Chrome\//.test(ua)) brief = "Chrome";
  else if (/Firefox\//.test(ua)) brief = "Firefox";
  else if (/Safari\//.test(ua)) brief = "Safari";
  const verMatch = ua.match(/(?:Edg|Chrome|Firefox|Safari)\/([\d.]+)/);
  if (verMatch) brief += " " + verMatch[1];
  return {
    url: window.location.href,
    host: window.location.host,
    protocol: window.location.protocol,
    isSecureContext: !!window.isSecureContext,
    hasMediaDevices: !!navigator.mediaDevices,
    hasGetUserMedia: !!navigator.mediaDevices?.getUserMedia,
    inIframe: window.self !== window.top,
    userAgentBrief: brief,
  };
}

export function getMicBlockReason(): { reason: MicBlockReason; message: string; shortMessage: string } {
  if (typeof navigator === "undefined") {
    return {
      reason: "unsupported",
      shortMessage: "当前页面环境无法访问麦克风。",
      message: "服务端渲染环境,无法访问麦克风 API。",
    };
  }
  const d = getMicDiagnostics();
  if (!isSecureMicContext()) {
    const short =
      `Edge 已识别，但 ${d.protocol}//${d.host} 不是安全上下文，浏览器故意禁用了麦克风。`;
    return {
      reason: "insecure",
      shortMessage: short,
      message:
        `${short}\n\n` +
        `修复(三选一):\n` +
        `① 本机 npm run dev，打开 http://localhost:${window.location.port || "3000"};\n` +
        `② SSH 隧道: ssh -L ${window.location.port || "3000"}:localhost:${window.location.port || "3000"} user@server;\n` +
        `③ 配置 HTTPS，或在 edge://flags 把 http://${d.host} 加为安全源后重启 Edge。`,
    };
  }
  if (!d.hasMediaDevices || !d.hasGetUserMedia) {
    const causes: string[] = [];
    if (d.inIframe) causes.push("页面在 iframe 内,父页面未授予 allow=\"microphone\"");
    causes.push("Edge IE 模式打开了本页(可在右上角菜单"
      + "「在 Microsoft Edge 中重新打开」)");
    causes.push("企业策略 / 浏览器扩展禁用了 MediaStreamApi");
    return {
      reason: "unsupported",
      shortMessage: `麦克风 API 不可用（${d.userAgentBrief}，isSecureContext=${d.isSecureContext}）。`,
      message:
        `浏览器没有暴露麦克风 API(navigator.mediaDevices = ${d.hasMediaDevices ? "存在" : "undefined"};` +
        `getUserMedia = ${d.hasGetUserMedia ? "存在" : "undefined"})。\n` +
        `当前:${d.userAgentBrief},${d.url},isSecureContext=${d.isSecureContext},inIframe=${d.inIframe}。\n` +
        `可能原因:\n - ${causes.join("\n - ")}`,
    };
  }
  return { reason: "ok", message: "", shortMessage: "" };
}

export function micApiAvailable(): boolean {
  return getMicBlockReason().reason === "ok";
}

export function isSecureMicContext(): boolean {
  if (typeof window === "undefined") return false;
  if (window.isSecureContext) return true;
  const h = window.location.hostname;
  return h === "localhost" || h === "127.0.0.1" || h === "[::1]";
}

export type MicPermissionState = "granted" | "denied" | "prompt" | "unsupported" | "insecure";

/** 查询 Permissions API 状态（不触发弹窗）。 */
export async function queryMicPermission(): Promise<MicPermissionState> {
  const block = getMicBlockReason();
  if (block.reason === "insecure") return "insecure";
  if (block.reason === "unsupported") return "unsupported";
  try {
    const status = await navigator.permissions.query({ name: "microphone" as PermissionName });
    return status.state as MicPermissionState;
  } catch {
    return "prompt";
  }
}

/** 向浏览器申请麦克风（必须在用户点击事件中调用）。 */
export async function requestMicStream(): Promise<MediaStream> {
  const block = getMicBlockReason();
  if (block.reason !== "ok") {
    throw new Error(block.message);
  }
  try {
    return await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (e) {
    throw new Error(formatMicError(e));
  }
}

/** 探测麦克风是否可用；成功则立即释放流。 */
export async function probeMicAccess(): Promise<{ ok: true } | { ok: false; message: string }> {
  let stream: MediaStream | null = null;
  try {
    stream = await requestMicStream();
    return { ok: true };
  } catch (e) {
    return { ok: false, message: e instanceof Error ? e.message : "无法访问麦克风" };
  } finally {
    stream?.getTracks().forEach((t) => t.stop());
  }
}

export function formatMicError(err: unknown): string {
  const name =
    err && typeof err === "object" && "name" in err ? String((err as { name: string }).name) : "";
  const host = typeof window !== "undefined" ? window.location.host : "";
  const insecureHint =
    host && !isSecureMicContext()
      ? ` 当前为 http://${host}，Edge/Chrome 仅允许 localhost 或 HTTPS；请改用 http://localhost:3000 或配置 HTTPS。`
      : "";
  switch (name) {
    case "NotAllowedError":
    case "PermissionDeniedError":
      return (
        "浏览器拒绝了麦克风权限。请点击地址栏左侧的锁/站点图标 → 麦克风 → 允许，然后刷新页面再试。" +
        insecureHint
      );
    case "NotFoundError":
    case "DevicesNotFoundError":
      return "未检测到麦克风设备，请确认已连接并在系统设置中启用。";
    case "NotReadableError":
    case "TrackStartError":
      return "麦克风被其他程序占用，请关闭占用麦克风的应用后重试。";
    case "SecurityError":
      return (
        "安全限制：浏览器不允许在此页面使用麦克风。" +
        (insecureHint || " 请通过 HTTPS 或 localhost 访问本站后再授权。")
      );
    case "OverconstrainedError":
      return "麦克风不满足录音要求，请更换设备或浏览器。";
    default:
      return (
        (err instanceof Error && err.message ? err.message : "无法访问麦克风，请检查浏览器权限") +
        insecureHint
      );
  }
}
