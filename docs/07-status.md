# 7. Status, verification and milestones

Honest status as of this build. "Verified" means exercised by automated tests in this repository.

## First vertical slice (spec 19.3) — built and tested end to end
1. Signup/login (Supabase Auth in the UI; backend JWT verification tested with signed tokens)
2. Consent gate (adult + guardian flow) ✔ tested
3. Diagnostic assessment → deterministic scoring → versioned learning profile ✔ tested
4. Rotational Motion PDF upload with security validation ✔ tested
5. Isolated extraction, structuring with grounding, profile-driven plan ✔ tested
6. Personalised content, JEE Main + Advanced questions ✔ tested with a **scripted test LLM**
7. Validation (math, MCQ logic, units, LaTeX, worked examples, provenance) ✔ tested
8. PDF rendering with Chromium + KaTeX ✔ tested (real PDF produced and text-checked)
9. Download, original access, practice, dashboard, deletion ✔ tested

Backend: **61 tests passing** (`pytest`). Frontend: `next build` and type-check pass; key screens were checked visually in a headless browser against the dashboard reference.

## Not yet done / needs a human
| Item | Status |
|---|---|
| Real LLM run | Pipeline and provider adapters are implemented; tests use a scripted model. **Run one real Rotational Motion, GOC and Integration document with your API key and review the output** before piloting. Prompt tuning will likely be needed. |
| Real Supabase project | Code targets Supabase Auth/Storage APIs; not run against a live project here. |
| Postgres | Migrations verified on SQLite and as offline Postgres SQL; run `alembic upgrade head` on a real Postgres to confirm RLS policies (they reference Supabase's `auth.uid()`). |
| OCR | PaddleOCR path is wired but not installed/tested here (`requirements-ocr.txt`). Scanned PDFs currently fail with a clear message if OCR is absent. |
| Chemistry / Maths pilot chapters | Pipeline is subject-agnostic; only the Physics slice was exercised. |
| Diagnostic validation | Not validated with students. Do not claim diagnostic accuracy. |
| Learning improvement | Not measured. Do not claim it until pilot data supports it. |
| Billing (Stripe), coupons | Deliberately not built (spec Part 14). |
| Frontend automated tests | Not written yet (Playwright e2e recommended next). |
| Legal review, DPIA, DMCA agent | Not done — drafts and placeholders only. |
| Security testing by a third party | Not done. Automated security tests only. |
| Analytics, marketing email | Not included (by design). |

## Milestones
- **M1 (this build):** vertical slice, security baseline, docs.
- **M2:** live Supabase + real LLM runs for the three pilot chapters; prompt tuning; Playwright e2e tests; OCR install; worker isolation in deployment.
- **M3:** pilot with 10–20 JEE aspirants (spec Part 18): measure diagnostic consistency (test–retest), recommendation usefulness, source coverage, math/question correctness via expert review, satisfaction; calibrate scoring thresholds; bank v2.
- **M4:** legal review and launch readiness (privacy policy, terms, consent verification method, incident runbook, DMCA if US-facing); then billing if needed.
