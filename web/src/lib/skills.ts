export type PracticeSkillId = "grammar" | "listening" | "speaking" | "reading" | "writing";

export type PracticeSkillMeta = {
  id: PracticeSkillId;
  label: string;
  subtitle: string;
  color: string;
  bg: string;
  status: "available" | "chat" | "soon";
  href?: string;
};

export const PRACTICE_SKILLS: PracticeSkillMeta[] = [
  {
    id: "grammar",
    label: "语法",
    subtitle: "选择题精练，夯实句法基础",
    color: "text-iris-700",
    bg: "bg-iris-50 border-iris-100",
    status: "available",
    href: "/practice/grammar",
  },
  {
    id: "listening",
    label: "听",
    subtitle: "听力理解，捕捉关键信息",
    color: "text-sky-700",
    bg: "bg-sky-50 border-sky-100",
    status: "available",
    href: "/practice/listening",
  },
  {
    id: "speaking",
    label: "说",
    subtitle: "和 Iris 对话，即时纠错",
    color: "text-amber-700",
    bg: "bg-amber-50 border-amber-100",
    status: "chat",
    href: "/chat",
  },
  {
    id: "reading",
    label: "读",
    subtitle: "篇章理解，稳步提升",
    color: "text-emerald-700",
    bg: "bg-emerald-50 border-emerald-100",
    status: "available",
    href: "/practice/reading",
  },
  {
    id: "writing",
    label: "写",
    subtitle: "短文表达，AI 批改打分",
    color: "text-violet-700",
    bg: "bg-violet-50 border-violet-100",
    status: "available",
    href: "/practice/writing",
  },
];

export const SKILL_LABELS: Record<string, string> = {
  grammar: "语法",
  listening: "听",
  speaking: "说",
  reading: "读",
  writing: "写",
};

export function isPracticeSkillAvailable(id: string): boolean {
  const meta = PRACTICE_SKILLS.find((s) => s.id === id);
  return meta?.status === "available";
}
