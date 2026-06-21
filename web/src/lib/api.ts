const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export type User = { id: string; handle: string; level: string };

export type AudioRef = {
  url: string;
  voice?: string;
  speed?: number;
  duration_ms?: number;
};

export type Question = {
  item_id: string;
  payload: {
    stem: string;
    options: string[];
    passage?: string;
    // 听力:有 audio 则播放录音；降级时只给 transcript，由浏览器朗读。
    transcript?: string;
    audio?: AudioRef;
    // 写作:options 为空 + guidance/min_words → 文本作答。
    guidance?: string;
    min_words?: number;
  };
  index: number;
  total: number;
  difficulty: number;
  skill?: string;
};

export type GradeResult = {
  is_correct: boolean | null;
  score?: number | null;
  comment_zh: string;
  errors: { original: string; correction: string; note_zh: string }[];
  correct_index?: number | null;
};

export type Stats = {
  answered: number;
  correct: number;
  accuracy: number;
  errors_total: number;
  errors_due: number;
  mastered: number;
  ability_grammar: number;
  ability_listening: number;
  ability_speaking: number;
  ability_reading: number;
  ability_writing: number;
};

export type LibraryItem = {
  id: string;
  skill: string;
  difficulty: number;
  concept_code?: string;
  stem_preview: string;
  last_attempt_at?: string;
};

function authHeaders(): HeadersInit {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("iris_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    const msg = typeof detail === "string" ? detail : detail?.msg || "请求失败";
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  register: (handle: string, password: string) =>
    request<{ access_token: string; user: User }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ handle, password }),
    }),

  login: (handle: string, password: string) =>
    request<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ handle, password }),
    }),

  me: () => request<User>("/api/auth/me"),

  startPractice: (n: number, skill = "grammar") =>
    request<{ session_id: string; question: Question }>("/api/practice/start", {
      method: "POST",
      body: JSON.stringify({ n, skill }),
    }),

  answer: (sessionId: string, answer: number, latencyMs: number) =>
    request<{
      result: GradeResult;
      done: boolean;
      next_question?: Question;
      stats?: Stats;
    }>(`/api/practice/${sessionId}/answer`, {
      method: "POST",
      body: JSON.stringify({ answer, latency_ms: latencyMs }),
    }),

  // 写作等主观题:提交自由文本作答。
  answerText: (sessionId: string, text: string, latencyMs: number) =>
    request<{
      result: GradeResult;
      done: boolean;
      next_question?: Question;
      stats?: Stats;
    }>(`/api/practice/${sessionId}/answer`, {
      method: "POST",
      body: JSON.stringify({ answer_text: text, latency_ms: latencyMs }),
    }),

  listItems: (params: {
    skill?: string;
    concept_code?: string;
    q?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.skill) qs.set("skill", params.skill);
    if (params.concept_code) qs.set("concept_code", params.concept_code);
    if (params.q) qs.set("q", params.q);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    const query = qs.toString();
    return request<{
      items: LibraryItem[];
      total: number;
      page: number;
      page_size: number;
    }>(`/api/items${query ? `?${query}` : ""}`);
  },

  dueReviews: () =>
    request<
      {
        id: string;
        skill: string;
        your_answer?: string;
        correct_answer: string;
        explanation_zh?: string;
        box: number;
      }[]
    >("/api/review/due"),

  submitReview: (errorId: string, remembered: boolean) =>
    request<{ ok: boolean }>(`/api/review/${errorId}`, {
      method: "POST",
      body: JSON.stringify({ remembered }),
    }),

  chat: (message: string, history: { role: string; content: string }[]) =>
    request<{
      reply_en: string;
      correction?: { original: string; better: string; note_zh: string };
      suggest_break: boolean;
      history: { role: string; content: string }[];
    }>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, history }),
    }),

  stats: () => request<Stats>("/api/stats"),
};
