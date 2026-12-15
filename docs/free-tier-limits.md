# Free Tier Limits Documentation

> **Important:** This document must be updated during Phase 0 by checking each provider's current official documentation. Do not assume numbers - verify from source.

## Gemini API (Google AI Studio)

**Source:** https://ai.google.dev/gemini-api/docs/rate-limits

| Limit | Free Tier Value | Notes |
|-------|----------------|-------|
| Requests per minute (RPM) | | Check current Flash model limits |
| Tokens per minute (TPM) | | Input + output tokens |
| Tokens per day (TPD) | | Daily quota |
| Available models | | Which Flash-class models are free |
| Data use policy | | Whether free tier inputs may be used to improve Google products |

**Mitigations implemented:**
- Token bucket rate limiter in `worker/app/llm/ratelimit.py`
- Daily budget guard per user in `worker/app/llm/usage.py`
- Section-by-section processing to spread quota usage
- Cache by file hash to avoid re-processing
- Resume after quota resets with clear user messaging

---

## Vercel (Hobby)

**Source:** https://vercel.com/docs/concepts/limits/overview

| Limit | Free Tier Value | Notes |
|-------|----------------|-------|
| Function timeout | | Max execution time for serverless functions |
| Bandwidth | | Monthly transfer limit |
| Function invocations | | Monthly invocation limit |
| Non-commercial restriction | | Personal/hobby projects only |

**Mitigations:**
- No heavy processing on Vercel - all long-running jobs on worker
- Pilot is non-commercial
- Static assets and API routes only

---

## Supabase (Free)

**Source:** https://supabase.com/docs/guides/platform/going-into-prod#free-tier-limits

| Limit | Free Tier Value | Notes |
|-------|----------------|-------|
| Database size | | Max Postgres database size |
| Storage size | | Max file storage |
| Max upload size | | Per-file upload limit |
| Project pause | | Inactivity pause period |
| Realtime limits | | Concurrent connections, messages/sec |
| Edge Functions | | If used |

**Mitigations:**
- Enforce `MAX_PDF_MB` client-side and server-side
- Periodic keep-alive to prevent project pause
- Clean up old/unused data
- Polling fallback when Realtime is limited

---

## Render (Free Web Service) / Hugging Face Spaces (Free)

**Source:** https://render.com/docs/free / https://huggingface.co/docs/hub/spaces-gpu

| Limit | Free Tier Value | Notes |
|-------|----------------|-------|
| Idle sleep | | Minutes of inactivity before spin-down |
| RAM | | Available memory |
| CPU | | Available compute |
| Ephemeral disk | | Disk space (lost on restart) |
| Build minutes | | Monthly build time |
| Custom domains | | Whether supported |

**Mitigations:**
- Keep memory low: stream pages, no full-document images in RAM
- `/health` pinging via GitHub Actions cron or UptimeRobot
- Persist nothing locally - all state in Supabase
- Process pages in small batches

---

## Overall Token Budget Estimation

Run `scripts/estimate_tokens.py` to estimate costs per PDF.

| Metric | Estimate | Notes |
|--------|----------|-------|
| Tokens per 150-page PDF (ingestion) | | Embeddings + synthesis |
| Tokens per 150-page PDF (synthesis) | | Map-reduce over sections |
| Tokens per Q&A session | | Retrieval + answer |
| Max PDFs per user per day | | Based on daily budget |

---

## Data Use & Privacy Compliance

| Provider | Free Tier Data Use | Acceptable for Licensed Content? |
|----------|-------------------|----------------------------------|
| Gemini API | | Check: "Google may use your content to improve our services" |
| Supabase | | Data stays in your project |
| Vercel | | Logs/metrics only |
| Render/HF | | Logs/metrics only |

**Action Required:** If Gemini free tier data use is unacceptable for licensed textbook content, document the paid-tier alternative and inform pilot users.

---

## Verification Checklist (Phase 0)

- [ ] All limits verified from official docs (not assumptions)
- [ ] Source URLs recorded above
- [ ] Mitigations implemented in code
- [ ] Pilot users informed of data use terms
- [ ] Paid-tier alternative documented if needed