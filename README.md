# NurseDeck

A responsive web app for final-year nursing students. Upload a dense topic PDF (120–200 pages) and get a structured, verified Topic Master Dashboard with clinical tables, drug-dosage cheat sheets, red-flag callouts, lab-value tables, and high-yield mnemonics — every fact linked to its exact PDF page and verbatim source quote.

## Architecture

```
nursedeck/
├── web/                 # Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
│   ├── app/             # Pages: /, /login, /d/[id], /d/[id]/ask, /d/[id]/study
│   ├── components/      # UI components
│   └── lib/             # Supabase client, utilities
├── worker/              # FastAPI (Python 3.11) on Render / HF Spaces
│   ├── app/             # Ingestion, synthesis, verification, RAG
│   └── Dockerfile
├── supabase/            # Postgres migrations + RLS
├── eval/                # Golden test set & evaluation harness
└── docs/                # Free-tier limits, decisions, runbook
```

## Prerequisites

- Node.js 20+
- Python 3.11+
- Supabase account (free tier)
- Google AI Studio account (Gemini API free tier)
- Vercel account (free tier)
- Render or Hugging Face Spaces account (free tier)
- GitHub account (for CI)

## Quick Start

### 1. Supabase Setup

1. Create a new Supabase project
2. Go to Settings > API and copy:
   - Project URL → `NEXT_PUBLIC_SUPABASE_URL`
   - Anon key → `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - Service role key → `SUPABASE_SERVICE_ROLE_KEY` (worker only!)
   - JWT secret → `SUPABASE_JWT_SECRET` (Settings > API > JWT Secret)
3. Run migrations in Supabase SQL editor:
   ```sql
   -- Run supabase/migrations/001_initial_schema.sql
   -- Run supabase/migrations/002_rls_policies.sql
   ```
4. Create private storage bucket `pdfs` with RLS policies (see migration 002)

### 2. Gemini API Setup

1. Go to https://aistudio.google.com/apikey
2. Create API key → `GEMINI_API_KEY`
3. Check current free tier model availability and update:
   - `GEMINI_MODEL_SYNTH` (Flash-class model for synthesis)
   - `GEMINI_MODEL_OCR` (Flash-class model for OCR)
   - `GEMINI_EMBED_MODEL` (embedding model)
   - `EMBED_DIM` (embedding dimension)

### 3. Web App (Vercel)

```bash
cd web
cp .env.example .env.local
# Fill in Supabase credentials
npm install
npm run dev
```

Deploy to Vercel:
1. Connect GitHub repo
2. Set root directory to `web`
3. Add environment variables from `.env.local`
4. Deploy

### 4. Worker (Render / HF Spaces)

#### Option A: Render (Docker)

1. Create new Web Service on Render
2. Connect GitHub repo
3. Set root directory to `worker`
4. Use Docker runtime
5. Add environment variables from `.env.example`
6. Deploy

#### Option B: Hugging Face Spaces (Docker)

1. Create new Space on HF
2. Select Docker template
3. Connect GitHub repo
4. Set root directory to `worker`
5. Add environment variables as Space secrets
6. Deploy

### 5. Verify Free Tier Limits

**Critical:** During Phase 0, check each provider's current official documentation and update `docs/free-tier-limits.md` with actual values. Do not assume numbers.

### 6. Run Migrations & Seed

```bash
# In Supabase SQL editor, run:
-- supabase/migrations/001_initial_schema.sql
-- supabase/migrations/002_rls_policies.sql
```

## Development

### Web App

```bash
cd web
npm run dev          # Start dev server
npm run lint         # ESLint
npm run typecheck    # TypeScript check
npm run test         # Vitest
npm run build        # Production build
```

### Worker

```bash
cd worker
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Database

```bash
# Apply migrations manually in Supabase SQL editor
# Or use Supabase CLI if configured
```

## Environment Variables

### Web (`web/.env.local`)

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon key |
| `NEXT_PUBLIC_WORKER_URL` | Worker API URL (e.g., https://nursedeck-worker.onrender.com) |
| `NEXT_PUBLIC_MAX_PDF_MB` | Max PDF upload size (default 50) |

### Worker (`worker/.env`)

| Variable | Description |
|----------|-------------|
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Service role key (server only!) |
| `SUPABASE_JWT_SECRET` | JWT secret for token verification |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL_SYNTH` | Synthesis model (Flash-class) |
| `GEMINI_MODEL_OCR` | OCR model (Flash-class) |
| `GEMINI_EMBED_MODEL` | Embedding model |
| `EMBED_DIM` | Embedding dimension (768 for text-embedding-004) |
| `QUOTE_MATCH_THRESHOLD` | Fuzzy match threshold (92) |
| `MAX_PDF_MB` | Max PDF size (50) |
| `MAX_PAGES` | Max pages per PDF (250) |
| `DAILY_TOKEN_BUDGET_PER_USER` | Daily token budget (500000) |
| `RETRIEVAL_MIN_SCORE` | RAG retrieval threshold (0.3) |
| `SYNTH_PAGES_PER_CALL` | Pages per synthesis call (8) |
| `WEB_ORIGIN` | Web app origin for CORS |
| `WORKER_PORT` | Worker port (8000) |
| `POLL_INTERVAL_SECONDS` | Job poll interval (5) |
| `MAX_JOB_ATTEMPTS` | Max job retries (3) |

## Project Structure Details

### Web Routes

| Route | Description |
|-------|-------------|
| `/` | Library - document list + upload |
| `/login` | Email/Google auth |
| `/d/[id]` | Topic Master Dashboard |
| `/d/[id]/ask` | Clinical RAG Q&A |
| `/d/[id]/study` | Flashcards & Quiz |
| `/d/[id]/pdf?page=N` | In-app PDF viewer |
| `/settings` | Theme, notifications, delete data |

### Worker API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Readiness probe |
| POST | `/api/ask` | Clinical RAG Q&A |
| POST | `/api/jobs/poll` | Internal job polling |
| POST | `/api/documents/{id}/reprocess` | Re-run synthesis |
| GET | `/api/documents/{id}/stats` | Verification stats |

## Key Principles (Non-Negotiable)

1. **Verifiable by design** — Every clinical fact has mechanically verified page + quote
2. **Source tiers visible** — SOURCE (direct), DERIVED (synthesis), INTUITION (analogy)
3. **Intuition cannot introduce facts** — No numbers, doses, drug names in intuition items
4. **Refuse over guess** — "Not found in this PDF" instead of hallucination
5. **Signal over noise** — Tables, bullets, callouts > paragraphs
6. **Exam prep only** — Permanent disclaimer: not for clinical decisions
7. **Tired-user UX** — Dark mode default, 44px tap targets, one-handed nav

## Testing

```bash
# Web tests
cd web && npm run test

# Worker tests
cd worker && pytest tests/ -v

# E2E tests (requires running services)
cd web && npx playwright test

# Evaluation harness
cd eval && python run_eval.py
```

## Deployment Checklist (Phase 9)

- [ ] RLS isolation tests pass
- [ ] Service role key only on worker
- [ ] JWT verification on all worker endpoints
- [ ] File type sniffing (magic bytes)
- [ ] Size and page limits enforced
- [ ] Rate limits configured
- [ ] CORS restricted to web origin
- [ ] Structured logging in worker
- [ ] Error boundary in web
- [ ] Admin page for monitoring (service-role gated)
- [ ] Quota UX for daily limits
- [ ] Cold-start handling with `/health` ping
- [ ] Onboarding flow with disclaimer acceptance
- [ ] Feedback button on every item
- [ ] README, runbook, decisions docs complete

## License

MIT — See LICENSE file for details.

## Disclaimer

> **Study aid only. Verify against your textbook and institutional protocols. Not for clinical decisions. Normal ranges and protocols vary by region and institution.**
