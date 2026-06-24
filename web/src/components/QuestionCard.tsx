import { Sparkles } from "lucide-react";
import { AudioPlayer } from "./AudioPlayer";
import { Card } from "./Card";
import { OptionButton } from "./OptionButton";
import { PassageBlock } from "./PassageBlock";
import { ProgressBar } from "./ProgressBar";
import { GradeResult, Question } from "@/lib/api";
import { SKILL_LABELS } from "@/lib/skills";

export function QuestionCard({
  question,
  selected,
  submitted,
  result,
  onSelect,
  text = "",
  onTextChange,
}: {
  question: Question;
  selected: number | null;
  submitted: boolean;
  result: GradeResult | null;
  onSelect: (i: number) => void;
  text?: string;
  onTextChange?: (s: string) => void;
}) {
  const correctIdx = result?.correct_index;
  const skillKey = question.skill || "grammar";
  const skillLabel = SKILL_LABELS[skillKey] || skillKey;
  const p = question.payload;
  const itemType = p.item_type || "comprehension";
  const isDictation = itemType === "dictation";
  const isPassive = itemType === "passive";
  const isWriting =
    skillKey === "writing" || (p.options.length === 0 && !isDictation && !isPassive);
  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const minWords = p.min_words;
  const isListeningSet =
    p.listening_mode === "set" && p.set_size && p.set_size > 1 && p.set_index;
  const audioKey = p.passage_id || question.item_id;

  function optionState(i: number): "default" | "selected" | "correct" | "wrong" | "disabled" {
    if (!submitted) return selected === i ? "selected" : "default";
    if (result?.is_correct && selected === i) return "correct";
    if (correctIdx === i) return "correct";
    if (selected === i && !result?.is_correct) return "wrong";
    return "disabled";
  }

  return (
    <div className="space-y-6">
      <ProgressBar current={question.index} total={question.total} />
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-full bg-iris-50 px-3 py-1 text-xs font-medium text-iris-700">
          难度 {question.difficulty.toFixed(2)}
        </span>
        {p.source_label && (
          <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700">
            {p.source_label}
          </span>
        )}
        {isListeningSet && (
          <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800">
            同段材料 · 第 {p.set_index}/{p.set_size} 题
          </span>
        )}
        {isDictation && (
          <span className="rounded-full bg-violet-50 px-3 py-1 text-xs font-medium text-violet-800">
            听写
          </span>
        )}
        {isPassive && (
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">
            精听
          </span>
        )}
      </div>
      {p.source_title && p.listening_mode === "set" && (
        <p className="text-sm font-medium text-stone-600">{p.source_title}</p>
      )}
      {question.payload.passage && <PassageBlock text={question.payload.passage} />}
      {(p.audio || p.transcript) && (
        <AudioPlayer
          key={audioKey}
          src={p.audio?.url}
          transcript={p.transcript}
          subtitleCues={p.subtitle_cues}
          externalUrl={p.external_url}
          allowTranscriptToggle={!submitted && !isDictation}
        />
      )}
      <Card>
        <div className="mb-2 flex items-center gap-2 text-iris-600">
          <Sparkles className="h-4 w-4" />
          <span className="text-xs font-medium uppercase tracking-wide">{skillLabel}</span>
        </div>
        <p className="text-lg font-medium leading-relaxed md:text-xl">
          {p.stem || "题目内容为空,请点“再来一组”重试"}
        </p>
        {isWriting && p.guidance && (
          <p className="mt-2 text-sm text-stone-500">{p.guidance}</p>
        )}
        {isDictation && (
          <p className="mt-2 text-sm text-stone-500">听完后在下方输入你听到的英文，标点可省略</p>
        )}
      </Card>
      {isWriting || isDictation ? (
        <div className="space-y-2">
          <textarea
            value={text}
            onChange={(e) => onTextChange?.(e.target.value)}
            disabled={submitted}
            rows={isDictation ? 4 : 8}
            placeholder={isDictation ? "在这里输入听写内容…" : "在这里用英文写作…"}
            className="w-full resize-y rounded-2xl border border-stone-200 bg-white p-4 text-base leading-relaxed outline-none focus:border-iris-400 focus:ring-2 focus:ring-iris-100 disabled:bg-stone-50 disabled:text-stone-500"
          />
          <div className="flex justify-end text-xs text-stone-400">
            {wordCount} 词{minWords ? ` · 建议至少 ${minWords} 词` : ""}
          </div>
        </div>
      ) : !isPassive ? (
        <div className="grid gap-3">
          {question.payload.options.map((opt, i) => (
            <OptionButton
              key={i}
              index={i}
              text={opt}
              state={optionState(i)}
              onClick={() => !submitted && onSelect(i)}
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}
