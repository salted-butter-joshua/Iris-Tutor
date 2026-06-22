"use client";

import { useCallback, useState } from "react";
import { WordPopover } from "./WordPopover";

const SPLIT_RE = /([a-zA-Z]+(?:'[a-zA-Z]+)?)/g;
const WORD_RE = /^[a-zA-Z]+(?:'[a-zA-Z]+)?$/;

export function SelectableText({
  text,
  className = "",
  source,
}: {
  text: string;
  className?: string;
  source?: string;
}) {
  const [active, setActive] = useState<{ word: string; rect: DOMRect } | null>(null);

  const onWordClick = useCallback((word: string, el: HTMLElement) => {
    setActive({ word, rect: el.getBoundingClientRect() });
  }, []);

  const parts = text.split(SPLIT_RE).filter((p) => p.length > 0);

  return (
    <>
      <span className={className}>
        {parts.map((part, i) => {
          if (WORD_RE.test(part)) {
            return (
              <button
                key={`${part}-${i}`}
                type="button"
                onClick={(e) => onWordClick(part, e.currentTarget)}
                className="cursor-pointer rounded px-0.5 hover:bg-iris-100 focus:outline-none focus:ring-1 focus:ring-iris-300"
              >
                {part}
              </button>
            );
          }
          return <span key={`t-${i}`}>{part}</span>;
        })}
      </span>
      {active && (
        <WordPopover
          word={active.word}
          anchorRect={active.rect}
          onClose={() => setActive(null)}
          source={source}
          context={text.slice(0, 120)}
        />
      )}
    </>
  );
}
