# 1. Architecture overview

Adhyay is a two-service system: a **Next.js frontend** (UI, Supabase Auth session) and a **FastAPI backend** (all business logic, scoring, document pipeline). Long-running generation runs in **Celery workers** off a Redis queue. Postgres holds structured data; private object storage holds PDFs.

```
 Browser ──(Supabase Auth: email/password, reset)──► Supabase Auth
    │  JWT (Bearer)                                       │ JWKS / secret
    ▼                                                     ▼
 Next.js 16 (Vercel) ── fetch ──► FastAPI API (Render/AWS) ──► PostgreSQL (RLS on)
   proxy.ts: session refresh,        │  verify JWT, ownership,      ▲
   route guard, CSP nonce            │  consent gate, rate limits   │
                                     ├──► Private storage (Supabase Storage / S3)
                                     └──► Redis ──► Celery worker (isolated)
                                                    ├ PDF inspect/extract (subprocess, rlimits)
                                                    ├ LLM provider (no tools, schema-validated)
                                                    ├ SymPy/Pint validation
                                                    └ Playwright/Chromium render (offline)
```

## Backend layout (`backend/app`)

| Module | Responsibility (spec 9.2 #) |
|---|---|
| `core/security.py` | JWT verification, `get_current_user`, consent gate, `require_admin`, `get_owned` (IDOR) — #1, #18 |
| `modules/onboarding` | `/me`, student profile — #2 |
| `modules/diagnostic/question_bank.py` | Versioned 17-item bank, error maps — #3 |
| `modules/diagnostic/router.py` | Attempt lifecycle, server-side grading — #4 |
| `modules/diagnostic/scoring.py` | Deterministic six-dimension scoring — #5 |
| `modules/profiles` | Versioned learning profiles, LLM explainer with fallback — #6 |
| `modules/recommendations` | Deterministic techniques + reasons — #7 |
| `modules/materials` | Upload validation, isolated PDF inspection — #8 |
| `modules/extraction` | Text, math lines, tables, figures, OCR fallback — #9 |
| `modules/structuring` | Chapter map + grounding — #10 |
| `modules/personalization` | Teaching plan (deterministic) + content generation — #11 |
| `modules/questions` | Generation → validation → cross-check loop — #12 |
| `modules/validation` | Math/units/MCQ/LaTeX checks, grounding, coverage — #13 |
| `modules/rendering` | Jinja → HTML → Playwright PDF, KaTeX — #14 |
| `modules/documents` | Materials/jobs/documents/history/downloads — #15 |
| `modules/privacy` | Consent, guardian consent, export, deletion — #17 |
| `core/audit.py`, `core/logging.py` | Audit log, structured JSON logs, security headers — #18 |
| Billing (#16) | **Not built** — intentionally deferred (spec Part 14). See `docs/07-status.md`. |

## Frontend routes (`frontend/src/app`)

| Route | Purpose | Auth |
|---|---|---|
| `/` | Landing (CTA, interactive illustrative preview, workflow) | public |
| `/signup`, `/login`, `/forgot-password`, `/reset-password`, `/auth/callback` | Supabase Auth flows | public |
| `/guardian/consent?token=` | Parent/guardian approval | public (token) |
| `/privacy`, `/terms` | Draft legal pages | public |
| `/consent` | Age band + consents (gate before processing) | user |
| `/onboarding` | Exam target, level, stage, optional preference | user + consent |
| `/assessment` | Diagnostic flow (instructions → questions → review → submit) | user + consent |
| `/profile` | Radar, focus, techniques, evidence, versions | user + consent |
| `/dashboard` | Six cards from the reference, real data only | user + consent |
| `/generate` | Subject/chapter/target + drag-and-drop upload → generation | user + consent |
| `/documents/[id]` | Real stage tracker, retry, download, original access, delete | user + consent |
| `/materials`, `/history`, `/practice`, `/assessments`, `/settings` | Lists, practice, data export, consent withdrawal, account deletion | user |

`src/proxy.ts` (Next 16's replacement for middleware) validates the Supabase session with `getUser()`, redirects unauthenticated users away from app routes, and sets a per-request nonce CSP. The UI is a guard only — every permission is enforced again by the API.

## Engineering decisions (where the spec was open or contradictory)

1. **Signup without age vs. minors' consent.** Spec says no DOB/age at signup *and* consent before processing a minor's data. Resolution: signup is email+password only; a separate consent gate after signup asks for an **age band** (not a DOB) and, for under-18s, sends a single-use, 72-hour guardian link. No assessment answers or uploads are processed before consent. *Needs legal review.*
2. **LLM never diagnoses.** Scoring, focus areas, techniques and the teaching plan are deterministic; the LLM only writes explanations/content within that plan and rephrases results.
3. **No synthetic progress.** The job record stores the real stage; the UI polls it. No percentages are shown for generation (upload progress is real byte progress).
4. **Questions that can't be verified are dropped.** Deterministic SymPy/Pint checks first; anything not symbolically verifiable is independently re-solved; disagreement → removed.
5. **Rendering is offline.** Self-hosted KaTeX and fonts; all page network requests aborted; LLM text passes through a no-HTML Markdown renderer.
6. **Cache Components / static prerendering off** in Next so every page can carry a CSP nonce; the app is client-data-driven so the cost is small.
7. **Provider-agnostic LLM.** `LLMProvider.generate_json` + Anthropic and OpenAI-compatible adapters; model names come from env.
8. **Diagram generation** uses controlled structures (comparison tables, step flows) rendered by our template plus original figures cropped from the PDF — the model never emits raw SVG/HTML.
9. **Dashboard "attendance/study time"** from the reference is replaced with *verified* activity: days with recorded assessments, uploads or practice, and chapter mastery from real practice answers.
10. **Billing deferred** (spec 14: "do not make subscriptions a prerequisite"); data model and security requirements documented for later.
