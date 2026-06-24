const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export type User = { id: string; handle: string; level: string };

export type AudioRef = {
  url: string;
  voice?: string;
  speed?: number;
  duration_ms?: number;
};

export type ListeningMode = "single" | "set" | "dictation" | "passive";
export type ListeningItemType = "comprehension" | "dictation" | "passive";

export type SubtitleCue = {
  start_ms: number;
  end_ms: number;
  text: string;
};

export type ListeningCorpusItem = {
  id: string;
  title: string;
  source: string;
  source_label: string;
  difficulty: number;
  question_count: number;
  excerpt: string;
  audio_url?: string | null;
  external_url?: string | null;
  has_subtitles?: boolean;
  is_builtin?: boolean;
  owner_id?: string | null;
};

export type ListeningSource = "ai" | "corpus";

export type Question = {
  item_id: string;
  payload: {
    stem: string;
    options: string[];
    passage?: string;
    transcript?: string;
    audio?: AudioRef;
    guidance?: string;
    min_words?: number;
    passage_id?: string;
    set_index?: number;
    set_size?: number;
    source?: string;
    source_title?: string;
    source_label?: string;
    listening_mode?: ListeningMode;
    item_type?: ListeningItemType;
    external_url?: string;
    subtitle_cues?: SubtitleCue[];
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
  errors: { original: string; correction: string; note_zh: string; error_type?: string }[];
  correct_index?: number | null;
  transcript?: string | null;
  dictation_score?: number | null;
  key_words?: KeyWord[];
};

export type KeyWord = {
  word: string;
  pos?: string;
  definition?: string;
  example?: string;
};

export type Stats = {
  answered: number;
  correct: number;
  accuracy: number;
  errors_total: number;
  errors_due: number;
  mastered: number;
  writing_answered: number;
  writing_avg_score: number;
  vocab_due: number;
  wordbook_count: number;
  ability_grammar: number;
  ability_listening: number;
  ability_speaking: number;
  ability_reading: number;
  ability_writing: number;
};

export type WordLookup = {
  word: string;
  phonetic?: string;
  pos?: string;
  definition: string;
  example?: string;
  audio_url?: string | null;
};

export type WordbookItem = {
  id: string;
  word: string;
  definition: string;
  pos?: string;
  phonetic?: string;
  source?: string;
  context?: string;
  box: number;
  created_at: string;
};

export type VocabReviewItem = {
  id: string;
  word: string;
  definition: string;
  pos?: string;
  phonetic?: string;
  example?: string;
  box: number;
};

export type VocabSummary = {
  total: number;
  due: number;
};

export type WordbookPage = {
  items: WordbookItem[];
  total: number;
  has_more: boolean;
  limit: number;
  offset: number;
};

export type VocabReviewPage = {
  items: VocabReviewItem[];
  total_due: number;
  has_more: boolean;
  limit: number;
};

export type WritingAttempt = {
  id: string;
  item_id: string;
  prompt: string;
  guidance?: string;
  answer: string;
  score?: number | null;
  comment_zh: string;
  key_words: KeyWord[];
  created_at: string;
};

export type SpeakingPrompt = {
  id: string;
  title_en: string;
  title_zh: string;
  prompt_en: string;
};

export type SpeechCapabilities = {
  stt_server: boolean;
  pronunciation_server: boolean;
  tts_server: boolean;
};

export type SpeakResult = {
  url: string;
  voice: string;
  speed: number;
};

export type TranscriptResult = {
  text: string;
  provider: string;
  language: string;
};

export type PronunciationWord = {
  word: string;
  score: number;
  issue: string;
};

export type PronunciationResult = {
  overall: number;
  transcript: string;
  reference: string;
  provider: string;
  words: PronunciationWord[];
};

export type TranslateResult = {
  translation: string;
  source: string;
};

export type LibraryItem = {
  id: string;
  skill: string;
  difficulty: number;
  concept_code?: string;
  stem_preview: string;
  last_attempt_at?: string;
};

export type DiscoverRanking = {
  id: string;
  concept_code: string;
  skill: string;
  difficulty: number;
  title: string;
  summary?: string | null;
  catalog_label?: string | null;
  stage: string;
  upvotes: number;
  downvotes: number;
  my_vote: -1 | 0 | 1;
  score: number;
  attempts: number;
  completion_rate: number;
  avg_score_7d?: number | null;
};

export type DiscoverFeed = {
  rankings: DiscoverRanking[];
  has_more: boolean;
  week_label: string;
  stage: string;
  page: number;
  page_size: number;
};

export type DiscoverWeek = {
  week_key: string;
  label: string;
  is_current: boolean;
  has_rankings: boolean;
};

export type PublicVocabDeck = {
  id: string;
  title: string;
  description: string;
  level: string;
  word_count: number;
};

export type PublicVocabDeckDetail = PublicVocabDeck & {
  words: string[];
};

export type DeckImportResult = {
  ok: boolean;
  deck_id: string;
  added: number;
  skipped: number;
  total: number;
  note?: string;
};

export type DiscoverSampleItem = {
  stem: string;
  options: string[];
};

export type DiscoverDetail = DiscoverRanking & {
  sample_item?: DiscoverSampleItem | null;
  recommended_item_id?: string;
  deck_id?: string;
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

async function uploadForm<T>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: authHeaders(),
    body: form,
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

  startPractice: (
    n: number,
    skill = "grammar",
    opts?: {
      listening_mode?: ListeningMode;
      listening_source?: ListeningSource;
      corpus_id?: string;
    },
  ) =>
    request<{ session_id: string; question: Question }>("/api/practice/start", {
      method: "POST",
      body: JSON.stringify({ n, skill, ...opts }),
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

  lookupWord: (word: string) =>
    request<WordLookup>(`/api/vocabulary/lookup?word=${encodeURIComponent(word)}`),

  vocabSummary: () => request<VocabSummary>("/api/vocabulary/summary"),

  wordbook: (params?: { limit?: number; offset?: number; source?: string }) => {
    const qs = new URLSearchParams();
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    if (params?.source) qs.set("source", params.source);
    const q = qs.toString();
    return request<WordbookPage>(`/api/vocabulary/wordbook${q ? `?${q}` : ""}`);
  },

  addToWordbook: (word: string, source?: string, context?: string) =>
    request<WordbookItem>("/api/vocabulary/wordbook", {
      method: "POST",
      body: JSON.stringify({ word, source, context }),
    }),

  removeFromWordbook: (id: string) =>
    request<{ ok: boolean }>(`/api/vocabulary/wordbook/${id}`, { method: "DELETE" }),

  dueVocab: (limit = 50) =>
    request<VocabReviewPage>(`/api/vocabulary/due?limit=${limit}`),

  submitVocabReview: (wordId: string, remembered: boolean) =>
    request<{ ok: boolean }>(`/api/vocabulary/${wordId}/review`, {
      method: "POST",
      body: JSON.stringify({ remembered }),
    }),

  enrichVocabWord: (wordId: string) =>
    request<VocabReviewItem>(`/api/vocabulary/${wordId}/enrich`, { method: "POST" }),

  writingHistory: (page = 1, pageSize = 20) =>
    request<{ items: WritingAttempt[]; total: number; page: number; page_size: number }>(
      `/api/writing/history?page=${page}&page_size=${pageSize}`,
    ),

  speechCapabilities: () => request<SpeechCapabilities>("/api/speech/capabilities"),

  listeningCorpus: () => request<ListeningCorpusItem[]>("/api/listening/corpus"),

  createListeningCorpus: (body: {
    title: string;
    transcript: string;
    source?: string;
    source_label?: string;
    difficulty?: number;
    external_url?: string;
    subtitle_cues?: SubtitleCue[];
    questions?: {
      stem: string;
      options: string[];
      answer: number;
      explanation_zh?: string;
    }[];
  }) =>
    request<ListeningCorpusItem>("/api/listening/corpus", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  deleteListeningCorpus: (id: string) =>
    request<{ ok: boolean }>(`/api/listening/corpus/${id}`, { method: "DELETE" }),

  uploadListeningAudio: (corpusId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return uploadForm<{ ok: boolean; audio_url: string }>(
      `/api/listening/corpus/${corpusId}/audio`,
      form,
    );
  },

  speak: (text: string, speed = 1) =>
    request<SpeakResult>("/api/speech/speak", {
      method: "POST",
      body: JSON.stringify({ text, speed }),
    }),

  speakingPrompts: () => request<SpeakingPrompt[]>("/api/speech/speaking/prompts"),

  transcribe: (blob: Blob, language = "en") => {
    const form = new FormData();
    form.append("file", blob, "recording.webm");
    form.append("language", language);
    return uploadForm<TranscriptResult>("/api/speech/transcribe", form);
  },

  pronounce: (blob: Blob, reference: string, language = "en") => {
    const form = new FormData();
    form.append("file", blob, "recording.webm");
    form.append("reference", reference);
    form.append("language", language);
    return uploadForm<PronunciationResult>("/api/speech/pronounce", form);
  },

  translate: (text: string, target = "zh") =>
    request<TranslateResult>("/api/speech/translate", {
      method: "POST",
      body: JSON.stringify({ text, target }),
    }),

  publicVocabDecks: () =>
    request<{ decks: PublicVocabDeck[] }>("/api/vocabulary/decks"),

  publicVocabDeck: (id: string) =>
    request<PublicVocabDeckDetail>(`/api/vocabulary/decks/${encodeURIComponent(id)}`),

  importPublicDeck: (id: string) =>
    request<DeckImportResult>(`/api/vocabulary/decks/${encodeURIComponent(id)}/import`, {
      method: "POST",
    }),

  discoverWeeks: () =>
    request<{ weeks: DiscoverWeek[] }>("/api/discover/weeks"),

  discoverRefresh: () =>
    request<{ ok: boolean; week_key: string; entries_written: number }>(
      "/api/discover/refresh",
      { method: "POST" },
    ),

  discoverFeed: (params?: {
    week?: string;
    skill?: string;
    difficulty?: string;
    stage?: string;
    page?: number;
    refresh?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.week) qs.set("week", params.week);
    if (params?.skill) qs.set("skill", params.skill);
    if (params?.difficulty) qs.set("difficulty", params.difficulty);
    if (params?.stage) qs.set("stage", params.stage);
    if (params?.page) qs.set("page", String(params.page));
    if (params?.refresh) qs.set("refresh", "true");
    const query = qs.toString();
    return request<DiscoverFeed>(`/api/discover/feed${query ? `?${query}` : ""}`);
  },

  discoverDetail: (id: string) => request<DiscoverDetail>(`/api/discover/${id}`),

  discoverVote: (id: string, vote: -1 | 0 | 1) =>
    request<{ ok: boolean }>(`/api/discover/${id}/vote`, {
      method: "POST",
      body: JSON.stringify({ vote }),
    }),
};
