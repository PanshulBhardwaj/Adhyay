# 2. Database schema and API

Migrations: `backend/migrations/versions/0001_initial_schema.py` (tables, FKs, checks, indexes) and `0002_row_level_security.py` (Postgres RLS + extra indexes). Models live in `backend/app/models/`.

## Tables

| Table | Key columns | Notes |
|---|---|---|
| `users` | id (= Supabase uid), email, account_status, age_band, processing_allowed | No DOB, no name. `age_band ∈ {unknown, under_18, adult}` |
| `user_roles` | user_id, role | Only writable via `scripts/grant_role.py`. No API writes. RLS: no user policy |
| `student_profiles` | user_id (unique), exam_target, academic_level, preparation_stage, preferences | |
| `diagnostic_questions` | id, bank_version, dimension, question_type, difficulty, question_content, answer_data, scoring_metadata, position, active | Seeded from the code bank; `answer_data` never sent to clients |
| `assessment_attempts` | user_id, bank_version, started_at, completed_at, status | |
| `assessment_responses` | attempt_id, question_id, answer, correctness, confidence (1–5), time_taken_ms, attempts, error_category | Unique per (attempt, question); range checks |
| `learning_profiles` | user_id, attempt_id, version, scoring_version, dimension_scores, primary/secondary_focus, strengths, recommendations, evidence, assessment_confidence | Immutable, versioned (unique user+version) |
| `study_materials` | user_id, subject, chapter, exam_target, display_filename, original_file_path (opaque key), sha256, size, page_count, processing_status, extracted, deleted_at | Extracted text & structure cached for regeneration |
| `generated_documents` | user_id, material_id, learning_profile_id, title, output_file_path, generation_status, validation_status, validation_report, teaching_plan, content | Pins the exact profile version |
| `generated_questions` | document_id, user_id, question_type, exam_category, difficulty, concept_tested, question_content, answer, solution, validation_status, validation_notes | Only validated questions are stored |
| `practice_attempts` | user_id, question_id, is_correct, time_taken_ms | Sole source of chapter mastery |
| `processing_jobs` | user_id, material_id, document_id, job_type, status, stage, progress_metadata, error_metadata, attempt_count, llm tokens, duration | Error metadata = code/message/stage only |
| `consent_records` | user_id, consent_type, consent_version, timestamp, status, actor | Append-only, versioned |
| `guardian_consent_requests` | user_id, guardian_email, token_hash, expires_at, used_at, decision | Only SHA-256 of token stored; single use |
| `audit_logs` | actor_id, action, resource_type, resource_id, timestamp, metadata | Forbidden keys filtered; UPDATE/DELETE revoked |

**Retention:** `scripts/purge_expired.py` (daily) deletes originals and generated PDFs older than `DOCUMENT_RETENTION_DAYS` and stale guardian requests. Account deletion removes all rows and files.

## API (`/api/v1`, Bearer Supabase JWT unless noted)

| Method | Path | Notes |
|---|---|---|
| GET | `/me` | Account state, consent, onboarding flags |
| PUT | `/me/student-profile` | Onboarding (no role fields exist) |
| GET / POST | `/consent` | Status / declare age band + consents (+ guardian email) |
| POST | `/consent/withdraw` | Stops processing immediately |
| GET / POST | `/guardian/consent/{token}` | **Public**, rate-limited, single-use token |
| GET | `/me/export` | JSON export of the user's data |
| DELETE | `/me` | Body `{"confirm":"DELETE MY ACCOUNT"}`; deletes data, files and Supabase auth user |
| GET / POST | `/assessments` | List / start-or-resume attempt (returns questions without answers) |
| PUT | `/assessments/{id}/responses/{qid}` | Save one answer; graded server-side; correctness not returned |
| POST | `/assessments/{id}/submit` | Score → new profile version (≥ 8 answers required) |
| GET | `/assessments/{id}/review` | Answers + explanations after submission |
| GET | `/profiles`, `/profiles/current`, `/profiles/{id}` | Versions / latest / one (with evidence) |
| POST | `/profiles/{id}/explain` | Plain-language explanation (LLM or deterministic fallback) |
| POST | `/materials` | Multipart upload (subject, chapter, exam_target, file) |
| GET | `/materials`, `/materials/{id}` | List / one |
| GET | `/materials/{id}/download` | Owner only; streams (dev) or short-lived signed URL |
| DELETE | `/materials/{id}` | Deletes original, extracted data, figures and derived documents |
| POST | `/materials/{id}/generate` | Creates document + job, enqueues worker; one active job per user |
| GET | `/jobs/{id}`; POST `/jobs/{id}/retry` | Real stage; retry failed (max 4 attempts) |
| GET | `/documents`, `/documents/{id}` | History / detail incl. teaching-plan summary |
| GET | `/documents/{id}/download` | Owner only, ready only |
| DELETE | `/documents/{id}` | Deletes generated file |
| GET | `/practice/questions?document_id=` | Questions without answers |
| POST | `/practice/questions/{id}/answer` | Grade, record, return solution |
| GET | `/dashboard/summary?period_days=` | Aggregates from stored records only |
| GET | `/admin/stats` | Admin role from DB; 404 otherwise; aggregates only |

Every resource route uses `get_owned()`, which returns the same 404 for "missing" and "not yours".
