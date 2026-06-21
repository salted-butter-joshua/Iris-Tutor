import { Card } from "./Card";
import { Button } from "./Button";

export function FlashCard({
  yourAnswer,
  correctAnswer,
  explanation,
  revealed,
  onReveal,
  onRemembered,
  onForgot,
}: {
  yourAnswer?: string;
  correctAnswer: string;
  explanation?: string;
  revealed: boolean;
  onReveal: () => void;
  onRemembered: () => void;
  onForgot: () => void;
}) {
  return (
    <Card className="min-h-[280px] flex flex-col justify-between">
      {!revealed ? (
        <>
          <div>
            <p className="text-sm text-stone-500">你之前的错误</p>
            <p className="mt-3 text-xl font-medium text-red-600 line-through">
              {yourAnswer || "—"}
            </p>
          </div>
          <Button onClick={onReveal} className="w-full">
            显示正确答案
          </Button>
        </>
      ) : (
        <>
          <div>
            <p className="text-sm text-stone-500">正确说法</p>
            <p className="mt-3 text-xl font-medium text-emerald-700">{correctAnswer}</p>
            {explanation && (
              <p className="mt-4 text-sm leading-relaxed text-stone-600">{explanation}</p>
            )}
          </div>
          <div className="mt-6 grid grid-cols-2 gap-3">
            <Button variant="success" onClick={onRemembered}>
              记住了
            </Button>
            <Button variant="secondary" onClick={onForgot}>
              再看看
            </Button>
          </div>
        </>
      )}
    </Card>
  );
}
