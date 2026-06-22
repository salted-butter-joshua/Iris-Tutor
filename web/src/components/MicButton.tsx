"use client";

import { Mic, Square } from "lucide-react";
import { clsx } from "clsx";

export function MicButton({
  recording,
  disabled,
  onClick,
  label,
}: {
  recording: boolean;
  disabled?: boolean;
  onClick: () => void;
  label?: string;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      aria-label={recording ? "停止录音" : "开始录音"}
      className={clsx(
        "flex flex-col items-center gap-2 rounded-2xl border px-6 py-4 transition-colors",
        recording
          ? "border-red-200 bg-red-50 text-red-700"
          : "border-stone-200 bg-white text-stone-700 hover:border-iris-300 hover:bg-iris-50",
        disabled && "opacity-50 cursor-not-allowed",
      )}
    >
      <span
        className={clsx(
          "flex h-14 w-14 items-center justify-center rounded-full",
          recording ? "bg-red-500 text-white animate-pulse" : "bg-iris-600 text-white",
        )}
      >
        {recording ? <Square className="h-6 w-6" /> : <Mic className="h-6 w-6" />}
      </span>
      <span className="text-sm font-medium">
        {label || (recording ? "点击停止" : "按住说话")}
      </span>
    </button>
  );
}
