export function CorrectionCard({
  original,
  better,
  note,
}: {
  original: string;
  better: string;
  note: string;
}) {
  return (
    <div className="ml-2 max-w-[85%] rounded-xl border-l-4 border-amber-500 bg-amber-50 px-4 py-3 text-sm">
      <p className="font-medium text-amber-800">自然纠错</p>
      <p className="mt-1 text-stone-800">
        <span className="line-through text-red-600">{original}</span>
        {" → "}
        <span className="font-medium text-emerald-700">{better}</span>
      </p>
      {note && <p className="mt-1 text-stone-600">{note}</p>}
    </div>
  );
}
