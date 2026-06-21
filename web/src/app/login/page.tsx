"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";

export default function LoginPage() {
  const { user, loading, login, register } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [handle, setHandle] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) {
    router.replace("/practice");
    return null;
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") await login(handle, password);
      else await register(handle, password);
      router.push("/practice");
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen">
      <div className="hidden flex-1 flex-col justify-between bg-gradient-to-br from-iris-50 via-white to-amber-50 p-12 lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-iris-600 text-white">
            <Sparkles className="h-6 w-6" />
          </div>
          <span className="text-2xl font-semibold">Iris</span>
        </div>
        <div>
          <h1 className="text-4xl font-semibold leading-tight tracking-tight text-stone-900">
            温暖的智能陪练
          </h1>
          <p className="mt-4 max-w-md text-lg text-stone-600">
            出题、判分、错题复习、自然对话纠错 — 像有一位耐心的学姐在身边。
          </p>
        </div>
        <p className="text-sm text-stone-400">Iris English Tutor · V1</p>
      </div>

      <div className="flex flex-1 items-center justify-center p-6">
        <Card className="w-full max-w-md">
          <h2 className="text-xl font-semibold lg:hidden">Iris</h2>
          <p className="mt-1 text-sm text-stone-500">
            {mode === "login" ? "欢迎回来" : "创建账号开始学习"}
          </p>
          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <div>
              <label className="text-sm font-medium text-stone-700">昵称</label>
              <input
                className="mt-1 w-full rounded-xl border border-stone-200 px-4 py-2.5 focus:border-iris-500 focus:outline-none focus:ring-2 focus:ring-iris-500/20"
                value={handle}
                onChange={(e) => setHandle(e.target.value)}
                required
                minLength={2}
                autoComplete="username"
              />
            </div>
            <div>
              <label className="text-sm font-medium text-stone-700">密码</label>
              <input
                type="password"
                className="mt-1 w-full rounded-xl border border-stone-200 px-4 py-2.5 focus:border-iris-500 focus:outline-none focus:ring-2 focus:ring-iris-500/20"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={4}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
              />
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? "请稍候…" : mode === "login" ? "登录" : "开始学习"}
            </Button>
          </form>
          <button
            type="button"
            className="mt-4 w-full text-center text-sm text-iris-600 hover:underline"
            onClick={() => setMode(mode === "login" ? "register" : "login")}
          >
            {mode === "login" ? "没有账号？注册" : "已有账号？登录"}
          </button>
        </Card>
      </div>
    </div>
  );
}
