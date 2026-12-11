# 4. Security threat model

Assets: students' assessment data and profiles (personal data, often of minors), uploaded documents (possibly copyrighted), generated documents, API keys, LLM budget.
Trust boundaries: browser ↔ API; API ↔ worker; worker ↔ PDF parser subprocess; worker ↔ LLM; API ↔ storage/DB.

| Threat (spec ref) | Control in code | Test |
|---|---|---|
| Stored/reflected XSS (11.1) | React escaping; `react-markdown` without raw HTML, links/images stripped, KaTeX `trust:false`; API returns JSON with `nosniff`; filenames sanitised; PDF renderer Markdown with `html:false` and escaped math; CSP with per-request nonce + `strict-dynamic` (`src/proxy.ts`); API CSP `default-src 'none'` | `test_xss_strings_are_stored_inert`, `test_markdown_renderer_escapes_html`, `test_filename_sanitized` |
| IDOR (11.2) | `get_owned()` on every resource; 404 for not-yours; practice/question queries filtered by user; Postgres RLS as second layer | `test_idor_across_students`, vertical-slice IDOR checks |
| Admin access / privilege escalation (11.3, 11.6) | Roles only in `user_roles`, granted via server CLI; JWT role claims ignored; admin routes 404; no writable role field anywhere | `test_no_self_promotion_to_admin`, `test_admin_from_db_role` |
| API key exposure (11.4, 11.12) | Keys only in backend env; frontend gets only `NEXT_PUBLIC_*` (Supabase publishable key, API URL); `.env` git-ignored; `.env.example` safe; gitleaks in CI | CI `secrets` job |
| Prompt injection via PDFs (11.5, 12) | No tools exposed to the model; random per-request data boundary; explicit untrusted-data preamble; schema-validated output only; grounding check for source-labelled content; per-user context only; suspicious-phrase detection logged as security event | `test_full_vertical_slice` (injection PDF) |
| Payment manipulation / coupon abuse (11.7, 11.8) | Billing not implemented. Requirements recorded in `docs/07-status.md` for when it is | — |
| Invalid numeric input (11.9) | Pydantic bounds on time, confidence, attempts, values, page/size limits in settings with `gt/le` | `test_invalid_enum_and_numeric_inputs`, upload size/page tests |
| OTP / login brute force (11.10) | Supabase Auth rate limits & OTP expiry (configure in Supabase dashboard: OTP expiry ≤ 10 min, rate limits on); generic error messages; API rate limits on sensitive endpoints; guardian tokens 256-bit, hashed, single-use, expiring, rate-limited | `test_minor_requires_guardian_consent`, `test_rate_limit` |
| SQL injection (11.11) | SQLAlchemy ORM / bound parameters only; no string SQL with user input | (structural) |
| File-upload attacks (11.13, 12) | Magic bytes at offset 0, MIME check, `%%EOF`, size and page limits; structure inspection in a resource-limited subprocess (RLIMIT_AS/CPU/FSIZE, timeout); reject JavaScript, Launch, embedded files, RichMedia, XFA, SubmitForm, ImportData, encryption, object bombs; opaque storage keys; private storage; owner-checked downloads; short-lived signed URLs | `test_upload_security.py` |
| Rendering-time exfiltration | Chromium offline context; all non-file requests aborted; template CSP | vertical slice renders offline |
| Cross-user leakage in AI context | Pipeline asserts material and profile belong to job owner; prompts contain only that material | pipeline ownership check |
| Sensitive logging (16) | No bodies/tokens/document text logged; audit metadata filters forbidden keys; error metadata limited to code/message/stage | `test_pipeline_failure_is_reported_safely` |
| Open redirect after login | `safeNext()` allows only same-site relative paths | (code) |
| JWT forgery / alg confusion | Fixed algorithm lists; audience and exp required; `none` rejected | `test_rejects_forged_and_expired_tokens` |

## Production hardening still required (not done here)
- Run document workers in a separate container with **no network egress except the LLM endpoint**, read-only root FS, seccomp; scale separately from the API.
- Antivirus scan (e.g. ClamAV) on upload as an extra layer.
- Supabase: enable leaked-password protection, CAPTCHA on signup/reset, set OTP expiry and auth rate limits.
- WAF / platform rate limiting in front of the API; Redis required in production for shared rate-limit state.
- Third-party penetration test. **No external security test has been performed.**
