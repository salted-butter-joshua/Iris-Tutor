-- Iris tutor schema (Postgres + pgvector)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  handle TEXT UNIQUE NOT NULL,
  password_hash TEXT,
  level TEXT NOT NULL DEFAULT 'B1',
  goals JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY,
  skill TEXT NOT NULL,
  difficulty REAL NOT NULL DEFAULT 0.5,
  concept_code TEXT,
  source TEXT NOT NULL DEFAULT 'generated',
  payload JSONB NOT NULL,
  search_text TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  item_id TEXT REFERENCES items(id),
  session_id TEXT,
  answer JSONB,
  is_correct INTEGER,
  score REAL,
  latency_ms INTEGER,
  affect_snapshot JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS errors (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  attempt_id TEXT,
  item_id TEXT,
  concept_code TEXT,
  skill TEXT NOT NULL,
  error_type TEXT,
  your_answer TEXT,
  correct_answer TEXT,
  explanation_zh TEXT,
  box INTEGER NOT NULL DEFAULT 1,
  review_count INTEGER NOT NULL DEFAULT 0,
  next_review TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learner_ability (
  user_id TEXT NOT NULL REFERENCES users(id),
  scope_type TEXT NOT NULL,
  scope_key TEXT NOT NULL,
  ability REAL NOT NULL DEFAULT 0.5,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, scope_type, scope_key)
);

CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  plan JSONB NOT NULL DEFAULT '[]',
  state JSONB NOT NULL DEFAULT '{}',
  affect TEXT,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ended_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_errors_due ON errors (user_id, next_review);
CREATE INDEX IF NOT EXISTS idx_items_skill ON items (skill, difficulty);
CREATE INDEX IF NOT EXISTS idx_items_skill_concept ON items (skill, concept_code);

ALTER TABLE attempts ADD COLUMN IF NOT EXISTS feedback JSONB;

CREATE TABLE IF NOT EXISTS word_cache (
  word TEXT PRIMARY KEY,
  data JSONB NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_words (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  word TEXT NOT NULL,
  definition JSONB NOT NULL,
  source TEXT,
  context TEXT,
  box INTEGER NOT NULL DEFAULT 1,
  review_count INTEGER NOT NULL DEFAULT 0,
  next_review TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, word)
);

CREATE INDEX IF NOT EXISTS idx_user_words_due ON user_words (user_id, next_review);

CREATE TABLE IF NOT EXISTS speech_cache (
  cache_key TEXT PRIMARY KEY,
  data JSONB NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
