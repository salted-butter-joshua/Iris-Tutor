export function PassageBlock({ text }: { text: string }) {
  return (
    <div className="max-h-48 overflow-y-auto rounded-xl bg-stone-50 p-4 text-sm leading-relaxed text-stone-700">
      {text}
    </div>
  );
}
