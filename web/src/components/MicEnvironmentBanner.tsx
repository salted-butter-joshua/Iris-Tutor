"use client";

import Link from "next/link";
import { AlertTriangle } from "lucide-react";
import { getMicBlockReason, getMicDiagnostics } from "@/lib/speech";

/** 非 HTTPS / 非 localhost 时，Edge 会隐藏麦克风 API —— 与浏览器品牌无关。 */
export function MicEnvironmentBanner({ className = "" }: { className?: string }) {
  if (typeof window === "undefined") return null;

  const block = getMicBlockReason();
  if (block.reason === "ok") return null;

  const diag = getMicDiagnostics();
  const port = window.location.port || "3000";

  return (
    <div
      className={`rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950 ${className}`}
      role="alert"
    >
      <div className="flex gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
        <div className="space-y-2">
          <p className="font-medium">
            {block.reason === "insecure"
              ? "不是 Edge 不支持麦克风，而是当前地址不允许使用"
              : "当前环境无法使用麦克风 API"}
          </p>
          <p className="text-amber-900/90">
            你正在用 <strong>{diag.userAgentBrief}</strong> 访问{" "}
            <code className="rounded bg-white/80 px-1 text-xs">{diag.url}</code>。
            {block.reason === "insecure" && (
              <>
                {" "}
                Edge / Chrome 仅在 <code className="text-xs">https://</code> 或{" "}
                <code className="text-xs">localhost</code> 下开放麦克风，局域网 IP 的 HTTP 会被禁用。
              </>
            )}
          </p>
          {block.reason === "insecure" && (
            <ul className="list-inside list-disc space-y-1 text-xs text-amber-900/90">
              <li>
                <strong>最快</strong>：本机执行 <code className="text-xs">cd web &amp;&amp; npm run dev</code>，打开{" "}
                <code className="text-xs">http://localhost:{port}</code>
              </li>
              <li>
                <strong>继续用服务器</strong>：SSH 隧道{" "}
                <code className="text-xs">ssh -L {port}:localhost:{port} user@your-host.example.com</code>，再开{" "}
                <code className="text-xs">http://localhost:{port}</code>
              </li>
              <li>
                <strong>临时</strong>：Edge 打开{" "}
                <code className="text-xs">edge://flags/#unsafely-treat-insecure-origin-as-secure</code>，加入{" "}
                <code className="text-xs">http://{diag.host}</code> 后重启
              </li>
            </ul>
          )}
          <Link href="/settings" className="inline-block text-xs font-medium text-iris-700 hover:underline">
            查看设置页诊断信息 →
          </Link>
        </div>
      </div>
    </div>
  );
}
