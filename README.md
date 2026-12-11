# Adhyay — personalised JEE learning platform

**Same syllabus. Different teaching approach.** A diagnostic assessment finds how a JEE aspirant struggles across six
dimensions; uploaded chapter PDFs are rebuilt into a personalised *hybrid* study document (source preserved and labelled,
teaching adapted, verified JEE Main + Advanced practice).

```
backend/    FastAPI · SQLAlchemy/Alembic · Celery · PyMuPDF · SymPy/Pint · Playwright PDF
frontend/   Next.js 16 · React 19 · Tailwind 4 · Framer Motion · Supabase Auth
docs/       Blueprint: architecture, schema & API, diagnostic/AI pipeline, threat model, compliance, deployment, status
```

Start here:
1. `docs/07-status.md` — what works, what is tested, what still needs a human (real LLM run, live Supabase, legal review).
2. `docs/06-deployment.md` — local setup on Windows/macOS/Linux and production deployment.
3. `docs/01-architecture.md` — design and the decisions taken where the spec was open.

Quick check: `cd backend && pip install -r requirements-dev.txt && playwright install chromium && pytest` (61 tests).

Important: the diagnostic has **not** been validated with students and no learning-improvement claims are made.
The legal pages are drafts for counsel. No third-party security test has been performed.
