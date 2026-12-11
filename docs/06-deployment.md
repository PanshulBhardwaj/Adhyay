# 6. Environment variables and deployment

## Backend (`backend/.env.example`)
| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development` / `production` (production refuses local storage and missing auth config) |
| `DATABASE_URL` | Postgres (`postgresql+psycopg://…`) |
| `SUPABASE_URL`, `SUPABASE_JWKS_URL` or `SUPABASE_JWT_SECRET` | JWT verification (JWKS preferred) |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only: private storage, auth-user deletion |
| `STORAGE_BACKEND`, `SUPABASE_STORAGE_BUCKET`, `LOCAL_STORAGE_ROOT` | Private storage (bucket must be **private**) |
| `REDIS_URL`, `CELERY_TASK_ALWAYS_EAGER` | Job queue (eager only for local dev without Redis) |
| `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL_REASONING`, `LLM_MODEL_FAST` | Provider-agnostic LLM |
| `MAX_UPLOAD_BYTES`, `MAX_PDF_PAGES` | Upload limits |
| `EMAIL_BACKEND`, `SMTP_*`, `EMAIL_FROM` | Transactional email |
| `DOCUMENT_RETENTION_DAYS` | Retention job |
| `PLAYWRIGHT_CHROMIUM_EXECUTABLE` | Optional system Chrome for rendering |

## Frontend (`frontend/.env.example`)
`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SITE_URL`. Never put service-role or LLM keys here.

## Local development (Windows, macOS, Linux)
```bash
docker compose up -d db redis            # Postgres + Redis
cd backend
python -m venv .venv && .venv\Scripts\activate   # (Windows)  |  source .venv/bin/activate
pip install -r requirements-dev.txt
playwright install chromium
copy .env.example .env                    # fill Supabase + LLM values
alembic upgrade head
uvicorn app.main:app --reload             # API on :8000
celery -A app.modules.jobs.worker worker -Q documents --pool=solo   # second terminal (solo pool on Windows)
pytest                                    # 61 tests

cd ../frontend
npm install
copy .env.example .env.local              # fill values
npm run dev                               # :3000
```
Note: the PDF parser's memory/CPU rlimits only apply on Linux; on Windows only the timeout applies. Run production workers on Linux.

Supabase setup: create project → Auth: enable email provider, set Site URL `http://localhost:3000`, add redirect `http://localhost:3000/auth/callback`; Storage: create private bucket `study-materials`. Grant yourself admin after first login: `python -m scripts.grant_role <your-user-uuid> admin`.

## Production
- Frontend: Vercel (set env vars; the proxy runs on every page request).
- API + worker: Render/AWS from `backend/Dockerfile` (two services: `uvicorn …` and `celery …`). Worker in an isolated network with egress only to the LLM API, storage and DB.
- Managed Postgres (Supabase Postgres works; run Alembic migrations), managed Redis, private object storage.
- Daily cron: `python -m scripts.purge_expired`.
- Secrets from the platform secret manager; different values per environment; rotate on exposure.
