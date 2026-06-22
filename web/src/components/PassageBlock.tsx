import { SelectableText } from "./SelectableText";

export function PassageBlock({ text, source = "reading" }: { text: string; source?: string }) {
  return (
    <div className="max-h-48 overflow-y-auto rounded-xl border-l-4 border-iris-400 bg-stone-50 p-4 text-sm leading-relaxed text-stone-700">
      <SelectableText text={text} source={source} />
    </div>
  );
}
