import { SelectableText } from "./SelectableText";

export function TranscriptPanel({ transcript }: { transcript: string }) {
  return (
    <div className="rounded-2xl border border-stone-200 bg-stone-50/80 p-4">
      <p className="mb-2 text-xs font-medium uppercase tracking-wide text-stone-400">
        听力原文
      </p>
      <div className="text-sm leading-relaxed text-stone-800">
        <SelectableText text={transcript} source="listening" />
      </div>
      <p className="mt-2 text-xs text-stone-400">点击单词可查释义并加入生词本</p>
    </div>
  );
}
