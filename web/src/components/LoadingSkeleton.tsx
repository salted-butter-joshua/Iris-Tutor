import { Card } from "./Card";

export function LoadingSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="h-2 rounded-full bg-stone-200" />
      <Card>
        <div className="h-4 w-24 rounded bg-stone-200" />
        <div className="mt-4 h-6 w-full rounded bg-stone-200" />
        <div className="mt-2 h-6 w-3/4 rounded bg-stone-200" />
      </Card>
      {[1, 2, 3, 4].map((i) => (
        <div key={i} className="h-16 rounded-xl bg-stone-200" />
      ))}
      <p className="text-center text-sm text-stone-500">Iris 正在出题…</p>
    </div>
  );
}
