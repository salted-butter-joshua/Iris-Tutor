import { clsx } from "clsx";

const LABELS = ["A", "B", "C", "D"];

type State = "default" | "selected" | "correct" | "wrong" | "disabled";

export function OptionButton({
  index,
  text,
  state = "default",
  onClick,
}: {
  index: number;
  text: string;
  state?: State;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={state === "disabled" || state === "correct" || state === "wrong"}
      className={clsx(
        "iris-lift flex w-full items-start gap-4 rounded-xl border p-4 text-left transition-all",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-iris-500",
        "min-h-[52px]",
        state === "default" && "border-stone-200 bg-white hover:border-iris-400 hover:bg-iris-50/50",
        state === "selected" && "border-iris-600 bg-iris-50 ring-2 ring-iris-600",
        state === "correct" && "border-emerald-500 bg-emerald-50",
        state === "wrong" && "border-red-400 bg-red-50",
        state === "disabled" && "opacity-60 cursor-not-allowed",
      )}
    >
      <span
        className={clsx(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-semibold",
          state === "correct" && "bg-emerald-600 text-white",
          state === "wrong" && "bg-red-500 text-white",
          state !== "correct" && state !== "wrong" && "bg-stone-100 text-stone-700",
        )}
      >
        {LABELS[index]}
      </span>
      <span className="pt-1 text-base leading-relaxed">{text}</span>
    </button>
  );
}
