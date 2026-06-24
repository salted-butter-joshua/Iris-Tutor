"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { MicEnvironmentBanner } from "@/components/MicEnvironmentBanner";
import { useAuth } from "@/lib/auth";
import {
  getMicBlockReason,
  getMicDiagnostics,
  isSecureMicContext,
  probeMicAccess,
  queryMicPermission,
  type MicDiagnostics,
  type MicPermissionState,
} from "@/lib/speech";
import { loadUserPrefs, MIC_PRIVACY_TEXT, saveUserPrefs, UserPrefs } from "@/lib/userPrefs";

export default function SettingsPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [prefs, setPrefs] = useState<UserPrefs>(loadUserPrefs());
  const [permState, setPermState] = useState<MicPermissionState>("prompt");
  const [micMsg, setMicMsg] = useState("");
  const [micBusy, setMicBusy] = useState(false);
  const [hostHint, setHostHint] = useState("");
  const [diag, setDiag] = useState<MicDiagnostics | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    setHostHint(window.location.host);
    setDiag(getMicDiagnostics());
    queryMicPermission().then(setPermState);
  }, []);

  const update = (patch: Partial<UserPrefs>) => {
    setPrefs(saveUserPrefs(patch));
  };

  const onConsentChange = async (checked: boolean) => {
    if (!checked) {
      setPrefs(saveUserPrefs({ micConsented: false, micBrowserGranted: false }));
      setMicMsg("");
      setPermState(await queryMicPermission());
      return;
    }
    setMicBusy(true);
    setMicMsg("");
    const result = await probeMicAccess();
    setMicBusy(false);
    if (result.ok) {
      const next = saveUserPrefs({ micConsented: true, micBrowserGranted: true });
      setPrefs(next);
      setPermState("granted");
      setMicMsg("浏览器麦克风已授权，可以开始跟读或口语练习。");
    } else {
      setPrefs(saveUserPrefs({ micConsented: false, micBrowserGranted: false }));
      setMicMsg(result.message);
      setPermState(await queryMicPermission());
    }
  };

  const requestBrowserMic = async () => {
    setMicBusy(true);
    setMicMsg("");
    const result = await probeMicAccess();
    setMicBusy(false);
    if (result.ok) {
      const next = saveUserPrefs({ micConsented: true, micBrowserGranted: true });
      setPrefs(next);
      setPermState("granted");
      setMicMsg("浏览器麦克风已授权，可以开始跟读或口语练习。");
    } else {
      setMicMsg(result.message);
      setPermState(await queryMicPermission());
    }
  };

  const permLabel: Record<MicPermissionState, string> = {
    granted: "已允许",
    denied: "已拒绝",
    prompt: "待授权",
    unsupported: "不支持",
    insecure: "需 HTTPS",
  };

  const micBlock = typeof window !== "undefined"
    ? getMicBlockReason()
    : { reason: "ok" as const, message: "", shortMessage: "" };

  if (loading || !user) return null;

  return (
    <AppShell>
      <Link href="/practice" className="text-sm text-iris-600 hover:underline">
        ← 返回
      </Link>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight">学习设置</h1>
      <p className="mt-1 text-sm text-stone-500">口语、转述与隐私偏好</p>

      <section className="mt-8 space-y-4">
        <h2 className="text-sm font-semibold text-stone-800">转述显示</h2>
        <p className="text-sm text-stone-600">
          开启后，口语练习中会实时显示 Iris 说的话（听到的）以及你的语音识别结果（你说的）。
        </p>
        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-stone-200 bg-white p-4">
          <span className="text-sm font-medium">显示转述文本</span>
          <input
            type="checkbox"
            checked={prefs.showTranscript}
            onChange={(e) => update({ showTranscript: e.target.checked })}
            className="h-5 w-5 rounded border-stone-300 text-iris-600"
          />
        </label>
        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-stone-200 bg-white p-4">
          <span className="text-sm font-medium">英文转述附加中文对照</span>
          <input
            type="checkbox"
            checked={prefs.showTranslation}
            onChange={(e) => update({ showTranslation: e.target.checked })}
            disabled={!prefs.showTranscript}
            className="h-5 w-5 rounded border-stone-300 text-iris-600 disabled:opacity-40"
          />
        </label>
      </section>

      <section className="mt-10 space-y-4">
        <h2 className="text-sm font-semibold text-stone-800">麦克风与隐私</h2>
        <MicEnvironmentBanner />
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm text-stone-600 leading-relaxed">
          {MIC_PRIVACY_TEXT}
        </div>
        <div className="rounded-xl border border-amber-100 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-medium">重要：勾选下方说明 ≠ 浏览器已授权</p>
          <p className="mt-2">
            应用内同意只是隐私确认；真正录音还需要浏览器弹出权限并选择「允许」。请点击下方按钮完成授权。
          </p>
          {!isSecureMicContext() && hostHint && (
            <p className="mt-2 font-medium">
              检测到 <code className="text-xs">http://{hostHint}</code>：Edge 会隐藏麦克风 API，这不是浏览器故障。
              请在本机打开 <code className="text-xs">http://localhost:{hostHint.split(":")[1] || "3000"}</code> 再授权。
            </p>
          )}
        </div>
        <ul className="list-inside list-disc space-y-1 text-sm text-stone-600">
          <li>录音默认仅用于实时转写与发音评分，不会长期保存（除非服务端显式开启存储）。</li>
          <li>可选对接 Voicebox（Whisper STT）或 Echoic 发音评分，均在您自托管的服务上运行。</li>
          <li>若曾点「拒绝」，需在浏览器地址栏 → 站点设置 → 麦克风 → 允许，然后刷新页面。</li>
        </ul>

        <div className="rounded-xl border border-stone-200 bg-white p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="text-stone-600">浏览器麦克风状态</span>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                permState === "granted" || prefs.micBrowserGranted
                  ? "bg-emerald-100 text-emerald-800"
                  : permState === "denied"
                    ? "bg-red-100 text-red-800"
                    : "bg-stone-100 text-stone-700"
              }`}
            >
              {prefs.micBrowserGranted ? "已授权" : permLabel[permState]}
            </span>
          </div>
          {micBlock.reason !== "ok" && (
            <p className="whitespace-pre-line text-xs text-red-600">{micBlock.shortMessage}</p>
          )}
          {diag && (
            <details className="rounded-lg border border-stone-200 bg-stone-50 p-3 text-xs text-stone-600">
              <summary className="cursor-pointer select-none font-medium">浏览器诊断信息(复制给开发者)</summary>
              <pre className="mt-2 overflow-auto whitespace-pre-wrap break-all">
{`URL:              ${diag.url}
浏览器:           ${diag.userAgentBrief}
协议:             ${diag.protocol}
isSecureContext:  ${diag.isSecureContext}
mediaDevices:     ${diag.hasMediaDevices}
getUserMedia:     ${diag.hasGetUserMedia}
inIframe:         ${diag.inIframe}`}
              </pre>
            </details>
          )}
          <Button
            type="button"
            className="w-full"
            disabled={micBusy}
            onClick={requestBrowserMic}
          >
            {micBusy ? "请求权限中…" : "授权浏览器麦克风"}
          </Button>
          {micMsg && (
            <p className={`whitespace-pre-line text-xs ${micMsg.includes("已授权") ? "text-emerald-700" : "text-red-600"}`}>
              {micMsg}
            </p>
          )}
        </div>

        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-stone-200 bg-white p-4">
          <span className="text-sm font-medium">我已阅读并同意上述说明</span>
          <input
            type="checkbox"
            checked={prefs.micConsented && prefs.micBrowserGranted}
            disabled={micBusy}
            onChange={(e) => onConsentChange(e.target.checked)}
            className="h-5 w-5 rounded border-stone-300 text-iris-600 disabled:opacity-40"
          />
        </label>
        {!prefs.micBrowserGranted && (
          <p className="text-xs text-amber-700">
            勾选时会请求浏览器麦克风权限，请在弹窗中选择「允许」。
          </p>
        )}
      </section>

      <section className="mt-10 space-y-2">
        <h2 className="text-sm font-semibold text-stone-800">服务端语音能力（可选）</h2>
        <p className="text-sm text-stone-600">
          配置 <code className="text-xs">TUTOR_VOICEBOX_URL</code>、
          <code className="text-xs">TUTOR_WHISPER_URL</code> 或{" "}
          <code className="text-xs">TUTOR_ECHOIC_URL</code> 可启用更高质量的 STT 与发音评分。
          未配置时自动降级为浏览器 Web Speech。
        </p>
      </section>

      <div className="mt-10 flex flex-wrap gap-3">
        <Button variant="secondary" onClick={() => router.push("/practice/speaking")}>
          去口语练习
        </Button>
        <Button variant="secondary" onClick={() => router.push("/practice/pronunciation")}>
          去发音实验室
        </Button>
      </div>
    </AppShell>
  );
}
