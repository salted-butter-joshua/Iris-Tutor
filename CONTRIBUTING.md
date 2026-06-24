# Contributing to Iris Tutor

Thanks for your interest! Iris Tutor is a personal-but-open project. PRs and issues are welcome.

## Quick local setup

```bash
# Backend
pip install -r requirements.txt
python smoke_test.py             # offline sanity check, no API key needed
uvicorn tutor.api.main:app --reload --port 8000

# Frontend
cd web && npm install && npm run dev
```

For the full stack (Postgres + Redis + MinIO + Kokoro TTS + Whisper STT), use Docker:

```bash
cp .env.example .env             # fill MINIMAX_API_KEY etc.
docker compose up -d --build
```

See [docs/deploy.md](docs/deploy.md) for the production layout.

## Design rules (please don't break)

These are load-bearing — most of the codebase relies on them:

1. **Deterministic logic ≠ LLM.** Difficulty, SRS, scoring routing, and ability updates are pure code — reproducible and auditable. LLMs only produce items, dialogue, and rubric grades.
2. **Contract-first.** Cross-component types live in `tutor/contracts.py` (Pydantic) and `tutor/api/schemas.py`. Change them deliberately, version them, never break consumers silently.
3. **Append-only `attempts`.** It is the source of truth — every other stat / model can be recomputed from it.
4. **Provider abstractions.** `LLMClient`, `TTSProvider`, `STTProvider`, `AudioStorage`, `PronunciationProvider` are the only seams that touch external services. Swapping vendors should not require business-logic changes.

## Adding a new skill (e.g. dictation, vocab quiz)

1. Implement `tutor.interfaces.ActivityPlugin` in `tutor/plugins/<name>.py`.
2. Register it in `tutor/api/deps.py`.
3. Add a frontend page (or extend `web/src/app/practice/[skill]/page.tsx`) if it needs a custom UI.
4. Difficulty mapping lives in `tutor/syntax_levels.py` — reuse it; don't reinvent.

The existing `grammar` / `reading` / `listening` / `writing` plugins are intentionally short. Use them as templates.

## Tests

```bash
python smoke_test.py              # core engine without LLM
python api_smoke_test.py          # FastAPI endpoints (mocked LLM)
cd web && npx tsc --noEmit        # frontend typecheck
```

## Commit style

Conventional Commits — `feat(scope):`, `fix(scope):`, `chore:`, `docs:`. Keep the subject under 72 chars; put context in the body. Include a short bilingual (zh/en) summary when the change touches user-facing copy.

## Code of conduct

Be kind, be specific, be reproducible. If something is unclear, open an issue first.
