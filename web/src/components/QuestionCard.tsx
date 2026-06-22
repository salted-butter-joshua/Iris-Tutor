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
  const isWriting = skillKey === "writing" || question.payload.options.length === 0;
  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const minWords = question.payload.min_words;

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
      <div className="flex items-center gap-2">
        <span className="rounded-full bg-iris-50 px-3 py-1 text-xs font-medium text-iris-700">
          难度 {question.difficulty.toFixed(2)}
        </span>
      </div>
      {question.payload.passage && <PassageBlock text={question.payload.passage} />}
      {(question.payload.audio || question.payload.transcript) && (
        <AudioPlayer
          key={question.item_id}
          src={question.payload.audio?.url}
          transcript={question.payload.transcript}
          allowTranscriptToggle={!submitted}
        />
      )}
      <Card>
        <div className="mb-2 flex items-center gap-2 text-iris-600">
          <Sparkles className="h-4 w-4" />
          <span className="text-xs font-medium uppercase tracking-wide">{skillLabel}</span>
        </div>
        <p className="text-lg font-medium leading-relaxed md:text-xl">
          {question.payload.stem || "题目内容为空,请点“再来一组”重试"}
        </p>
        {isWriting && question.payload.guidance && (
          <p className="mt-2 text-sm text-stone-500">{question.payload.guidance}</p>
        )}
      </Card>
      {isWriting ? (
        <div className="space-y-2">
          <textarea
            value={text}
            onChange={(e) => onTextChange?.(e.target.value)}
            disabled={submitted}
            rows={8}
            placeholder="在这里用英文写作…"
            className="w-full resize-y rounded-2xl border border-stone-200 bg-white p-4 text-base leading-relaxed outline-none focus:border-iris-400 focus:ring-2 focus:ring-iris-100 disabled:bg-stone-50 disabled:text-stone-500"
          />
          <div className="flex justify-end text-xs text-stone-400">
            {wordCount} 词{minWords ? ` · 建议至少 ${minWords} 词` : ""}
          </div>
        </div>
      ) : (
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
      )}
    </div>
  );
}
