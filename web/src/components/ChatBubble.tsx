import { clsx } from "clsx";

export function ChatBubble({
  role,
  content,
}: {
  role: "user" | "assistant";
  content: string;
}) {
  const isUser = role === "user";
  return (
    <div className={clsx("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={clsx(
          "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed md:text-base",
          isUser
            ? "bg-white border border-stone-200 text-stone-900"
            : "bg-iris-50 text-stone-900",
        )}
      >
        {!isUser && <p className="mb-1 text-xs font-medium text-iris-600">Iris</p>}
        {content}
      </div>
    </div>
  );
}
