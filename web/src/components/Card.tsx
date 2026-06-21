import { clsx } from "clsx";
import { HTMLAttributes } from "react";

export function Card({ className, children, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={clsx(
        "rounded-2xl border border-stone-200/80 bg-white p-6 shadow-sm md:p-8",
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}
