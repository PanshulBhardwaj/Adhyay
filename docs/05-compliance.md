# 5. Privacy, legal and consumer compliance (engineering view)

This is an engineering implementation of the spec's requirements. **It is not legal advice and has not been reviewed by counsel.** Have qualified lawyers review the onboarding, age-assurance and consent flows, the privacy policy and the terms before launch.

## Children and age assurance
- Signup: email + password only. No DOB, no age question (spec 3.2, 13.1).
- Consent gate (`/consent`) before any processing of assessment answers or uploads: age band only (`under_18` / `adult`).
- Under 18 (the "child" threshold under India's DPDP Act): guardian email → single-use 72 h link → guardian confirms relationship and grants/denies → append-only consent records with `actor=guardian`. Processing stays blocked until granted.
- Withdrawal (`/consent/withdraw`) blocks processing immediately. Guardians can request withdrawal/deletion via the contact in the privacy policy (operational process needed).
- **Open items for counsel:** whether email-link consent is "verifiable" enough under the DPDP Rules (and their phased commencement dates — check the current schedule), COPPA if any US users under 13 are possible, GDPR Art. 8 if serving the EU; whether to add stronger age assurance.
- No advertising, no profiling for advertising, no sale of data. The learning profile is used only to adapt study material.

## Data minimisation and rights
- Stored: email, age band, preparation details, assessment responses, profiles, uploads, generated content, practice answers, consent and audit records. Not stored: DOB, name, phone, address, IP in application tables.
- Access/export: `GET /me/export`. Correction: onboarding edit. Deletion: per file, per document, whole account (`DELETE /me`, also deletes the Supabase auth user when the service key is configured).
- Retention: `DOCUMENT_RETENTION_DAYS` (default 365) via `scripts/purge_expired.py`. Define log retention at the platform.
- Uploaded content is not used for model training; choose LLM providers/settings with zero training on API data and sign their DPA.

## Third-party requests
- Fonts self-hosted (`@fontsource-variable/*` in the app, bundled WOFF2 in PDFs). No Google Fonts calls.
- No analytics or session replay included. If added: off by default, mask all inputs, never capture passwords/OTPs/answers/documents, consent where required, opt-out, retention limits, DPA review.
- CSP `connect-src` restricts browser calls to the app, API and Supabase.

## Marketing email
Not implemented. Only transactional email (guardian consent). If added: separate sender/stream, accurate sender, non-deceptive subjects, postal address, working unsubscribe honoured within the legal period, suppression list, stored preferences.

## Subscriptions (when added)
Hosted Stripe Checkout created server-side; verified signed webhooks with idempotency; server-side subscription state; never trust client redirects. Show recurring price, interval, trial and post-trial price, auto-renewal and cancellation terms next to the purchase button; affirmative consent; easy online cancellation; confirmation email with terms (consider California ARL and Indian consumer rules, incl. RBI e-mandate rules for recurring card payments).

## Copyright / DMCA
- Terms require users to upload only material they may use for personal study; outputs are for personal use.
- Before a US-facing launch relying on DMCA safe harbour: register a designated agent with the US Copyright Office, publish agent details, implement notice/counter-notice handling and a repeat-infringer policy. Placeholders exist in `/terms`.
- Generated questions are labelled as AI-generated, never as previous-year JEE papers.

## Incident response
Maintain an incident runbook: detection (audit/security logs), containment, key rotation, assessment, notification to affected users and the Data Protection Board / other regulators within required timelines.
