"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { DictationFeedback } from "@/components/DictationFeedback";
import { FeedbackPanel } from "@/components/FeedbackPanel";
import { TranscriptPanel } from "@/components/TranscriptPanel";
import { ListeningStartPanel } from "@/components/ListeningStartPanel";
import { PracticeGeneratingState } from "@/components/PracticeGeneratingState";
import { QuestionCard } from "@/components/QuestionCard";
import { useAuth } from "@/lib/auth";
import { api, GradeResult, ListeningMode, ListeningSource, Question, Stats } from "@/lib/api";
import { isPracticeSkillAvailable, SKILL_LABELS } from "@/lib/skills";

export default function SkillPracticePage() {
  const params = useParams();
  const skill = typeof params.skill === "string" ? params.skill : "grammar";
  const { user, loading } = useAuth();
  const router = useRouter();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [pendingNext, setPendingNext] = useState<Question | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [result, setResult] = useState<GradeResult | null>(null);
  const [finalStats, setFinalStats] = useState<Stats | null>(null);
  const [busy, setBusy] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [questionCount, setQuestionCount] = useState(5);
  const [startedAt, setStartedAt] = useState(0);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!loading && user && !isPracticeSkillAvailable(skill)) {
      router.replace("/practice");
    }
  }, [loading, user, skill, router]);

  const resetRound = () => {
    setSessionId(null);
    setQuestion(null);
    setPendingNext(null);
    setFinalStats(null);
    setSubmitted(false);
    setResult(null);
    setSelected(null);
    setText("");
  };

  const isWriting = skill === "writing";
  const itemType = question?.payload.item_type;
  const isDictation = itemType === "dictation";
  const isPassive = itemType === "passive";
  const needsText = isWriting || isDictation;

  const start = useCallback(
    async (
      n: number,
      listeningOpts?: {
        listening_mode: ListeningMode;
        listening_source: ListeningSource;
        corpus_id?: string;
      },
    ) => {
      setError("");
      setGenerating(true);
      resetRound();
      try {
        const res = await api.startPractice(
          n,
          skill,
          skill === "listening" ? listeningOpts : undefined,
        );
        setSessionId(res.session_id);
        setQuestion(res.question);
        setStartedAt(Date.now());
      } catch (e) {
        setError(e instanceof Error ? e.message : "出题失败");
      } finally {
        setGenerating(false);
      }
    },
    [skill],
  );

  const handleSubmit = async () => {
    if (!sessionId || busy) return;
    if (isPassive) {
      /* 纯听：无需输入 */
    } else if (needsText ? !text.trim() : selected === null) return;
    setBusy(true);
    setError("");
    try {
      const latency = Date.now() - startedAt;
      const res =
        isPassive || needsText
          ? await api.answerText(sessionId, isPassive ? "" : text, latency)
          : await api.answer(sessionId, selected as number, latency);
      setSubmitted(true);
      setResult(res.result);
      if (res.done) {
        setFinalStats(res.stats || null);
        setPendingNext(null);
      } else {
        setPendingNext(res.next_question || null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "提交失败");
    } finally {
      setBusy(false);
    }
  };

  const goNext = () => {
    if (!pendingNext) return;
    setQuestion(pendingNext);
    setPendingNext(null);
    setSelected(null);
    setText("");
    setSubmitted(false);
    setResult(null);
    setStartedAt(Date.now());
  };

  const label = SKILL_LABELS[skill] || skill;

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-stone-500">加载中…</p>
      </div>
    );
  }

  return (
    <AppShell>
      <Link href="/practice" className="text-sm text-iris-600 hover:underline">
        ← 返回练习 Hub
      </Link>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight">{label}练习</h1>
      <p className="mt-1 text-sm text-stone-500">
        {isWriting
          ? "用英文写作，Iris 即时批改打分"
          : skill === "listening"
            ? "选择模式与语料，听录音作答"
            : "点选答案，即时反馈"}
      </p>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      {finalStats ? (
        <EmptyState
          title="本轮练习完成！"
          description={`正确率 ${finalStats.accuracy}% · 累计答题 ${finalStats.answered} 道`}
          action={<Button onClick={resetRound}>再来一组</Button>}
        />
      ) : !question && !generating ? (
        skill === "listening" ? (
          <ListeningStartPanel
            questionCount={questionCount}
            onQuestionCount={setQuestionCount}
            onStart={(opts) => start(questionCount, opts)}
          />
        ) : (
          <div className="mt-8 space-y-6">
            <EmptyState
              title="准备好开始了吗？"
              description="Iris 会根据你的能力自适应出题难度"
            />
            <div className="flex justify-center gap-2">
              {[5, 10].map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setQuestionCount(n)}
                  className={`rounded-xl px-4 py-2 text-sm font-medium ${
                    questionCount === n
                      ? "bg-iris-600 text-white"
                      : "border border-stone-200 bg-white text-stone-600"
                  }`}
                >
                  {n} 题
                </button>
              ))}
            </div>
            <div className="flex justify-center">
              <Button onClick={() => start(questionCount)} className="px-8 py-3 text-base">
                开始练习
              </Button>
            </div>
          </div>
        )
      ) : generating ? (
        <PracticeGeneratingState onCancel={() => setGenerating(false)} />
      ) : question ? (
        <div className="mt-8 space-y-6">
          <QuestionCard
            question={question}
            selected={selected}
            submitted={submitted}
            result={result}
            onSelect={setSelected}
            text={text}
            onTextChange={setText}
          />
          {submitted && result && (
            isDictation ? (
              <DictationFeedback result={result} />
            ) : (
              <FeedbackPanel result={result} />
            )
          )}
          {submitted && result?.transcript && skill === "listening" && (
            <TranscriptPanel transcript={result.transcript} />
          )}
          <div className="flex gap-3">
            {!submitted ? (
              <Button
                className="flex-1"
                disabled={busy || (needsText ? !text.trim() : isPassive ? false : selected === null)}
                onClick={handleSubmit}
              >
                {busy
                  ? isDictation
                    ? "评分中…"
                    : isWriting
                      ? "批改中…"
                      : "判分中…"
                  : isPassive
                    ? "听完了，继续"
                    : isDictation
                      ? "提交听写"
                      : isWriting
                        ? "提交作文"
                        : "提交答案"}
              </Button>
            ) : pendingNext ? (
              <Button className="flex-1" onClick={goNext}>
                下一题
              </Button>
            ) : null}
          </div>
        </div>
      ) : null}
    </AppShell>
  );
}
