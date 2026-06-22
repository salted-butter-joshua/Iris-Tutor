"use client";

/** 转述面板：显示听到的（Iris）与说出的（用户）文本。 */
export function LiveTranscriptPanel({
  heard,
  spoken,
  translation,
}: {
  heard?: string;
  spoken?: string;
  translation?: string;
}) {
  if (!heard && !spoken) return null;
  return (
    <div className="space-y-3 rounded-2xl border border-stone-200 bg-stone-50 p-4 text-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-stone-400">转述</p>
      {heard && (
        <div>
          <p className="text-xs text-stone-500">听到的</p>
          <p className="mt-1 text-stone-800">{heard}</p>
          {translation && (
            <p className="mt-1 text-stone-500">{translation}</p>
          )}
        </div>
      )}
      {spoken && (
        <div>
          <p className="text-xs text-stone-500">你说的</p>
          <p className="mt-1 font-medium text-iris-800">{spoken}</p>
        </div>
      )}
    </div>
  );
}
