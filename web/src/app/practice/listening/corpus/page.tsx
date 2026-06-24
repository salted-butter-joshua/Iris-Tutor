"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { useAuth } from "@/lib/auth";
import { api, ListeningCorpusItem } from "@/lib/api";

export default function ListeningCorpusPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<ListeningCorpusItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [transcript, setTranscript] = useState("");
  const [externalUrl, setExternalUrl] = useState("");
  const [uploadId, setUploadId] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  const reload = () => api.listeningCorpus().then(setItems).catch(() => setItems([]));

  useEffect(() => {
    if (user) reload();
  }, [user]);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !transcript.trim()) return;
    setBusy(true);
    setError("");
    try {
      const row = await api.createListeningCorpus({
        title: title.trim(),
        transcript: transcript.trim(),
        external_url: externalUrl.trim() || undefined,
        source: "custom",
        source_label: "我的语料",
      });
      setTitle("");
      setTranscript("");
      setExternalUrl("");
      setUploadId(row.id);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建失败");
    } finally {
      setBusy(false);
    }
  };

  const onUpload = async (id: string, file: File) => {
    setBusy(true);
    setError("");
    try {
      await api.uploadListeningAudio(id, file);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    } finally {
      setBusy(false);
    }
  };

  const onDelete = async (id: string) => {
    if (!confirm("确定删除这条语料？")) return;
    setBusy(true);
    try {
      await api.deleteListeningCorpus(id);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    } finally {
      setBusy(false);
    }
  };

  if (loading || !user) return null;

  return (
    <AppShell>
      <Link href="/practice/listening" className="text-sm text-iris-600 hover:underline">
        ← 返回听力练习
      </Link>
      <h1 className="mt-2 text-2xl font-semibold">听力语料管理</h1>
      <p className="mt-1 text-sm text-stone-500">
        上传 transcript 与可选音频；内置 TED 语料不可删除。配置 TUTOR_AUDIO_DIR 后可上传 mp3。
      </p>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      <form onSubmit={onCreate} className="mt-8 space-y-4 rounded-2xl border border-stone-200 bg-white p-5">
        <h2 className="font-medium text-stone-800">新建语料</h2>
        <input
          className="w-full rounded-xl border border-stone-200 px-3 py-2 text-sm"
          placeholder="标题"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <textarea
          className="w-full rounded-xl border border-stone-200 px-3 py-2 text-sm"
          rows={5}
          placeholder="英文 transcript（听写/字幕用）"
          value={transcript}
          onChange={(e) => setTranscript(e.target.value)}
        />
        <input
          className="w-full rounded-xl border border-stone-200 px-3 py-2 text-sm"
          placeholder="原视频链接（可选，如 TED URL）"
          value={externalUrl}
          onChange={(e) => setExternalUrl(e.target.value)}
        />
        <Button type="submit" disabled={busy}>
          保存语料
        </Button>
      </form>

      {uploadId && (
        <div className="mt-4 rounded-xl border border-sky-100 bg-sky-50 p-4 text-sm">
          <p className="text-sky-800">语料已创建，可上传音频：</p>
          <input
            type="file"
            accept="audio/*"
            className="mt-2 text-xs"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onUpload(uploadId, f);
            }}
          />
        </div>
      )}

      <div className="mt-8 space-y-3">
        <h2 className="font-medium text-stone-800">语料列表</h2>
        {items.map((c) => (
          <div key={c.id} className="rounded-xl border border-stone-200 bg-white p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="font-medium">{c.title}</p>
                <p className="text-xs text-stone-500">
                  {c.source_label}
                  {c.is_builtin ? " · 内置" : " · 我的"}
                  {c.has_subtitles ? " · 字幕" : ""}
                  {c.audio_url ? " · 已上传音频" : ""}
                </p>
              </div>
              {!c.is_builtin && (
                <Button variant="secondary" className="text-xs" onClick={() => onDelete(c.id)}>
                  删除
                </Button>
              )}
            </div>
            <p className="mt-2 line-clamp-2 text-xs text-stone-600">{c.excerpt}</p>
            {!c.is_builtin && (
              <label className="mt-2 inline-block cursor-pointer text-xs text-sky-600">
                上传/更换音频
                <input
                  type="file"
                  accept="audio/*"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) onUpload(c.id, f);
                  }}
                />
              </label>
            )}
            {c.external_url && (
              <a
                href={c.external_url}
                target="_blank"
                rel="noopener noreferrer"
                className="ml-3 text-xs text-amber-700 hover:underline"
              >
                原视频
              </a>
            )}
          </div>
        ))}
      </div>
    </AppShell>
  );
}
