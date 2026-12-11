"""Row-level security and retention helpers (PostgreSQL / Supabase only).

The API connects with a server role and enforces ownership in code (app/core/security.get_owned).
RLS is a second line of defence: if any client ever talks to these tables directly with a user JWT
(e.g. via Supabase PostgREST), it can only ever see its own rows, and can never write roles.

Revision ID: 0002
Revises: 0001
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

OWNED = ["student_profiles", "assessment_attempts", "learning_profiles", "study_materials", "generated_documents",
         "generated_questions", "practice_attempts", "processing_jobs", "consent_records", "guardian_consent_requests"]


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in OWNED:
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY {t}_owner_select ON {t} FOR SELECT USING (user_id = auth.uid())")
    op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY users_self_select ON users FOR SELECT USING (id = auth.uid())")
    op.execute("ALTER TABLE assessment_responses ENABLE ROW LEVEL SECURITY")
    op.execute("""CREATE POLICY responses_owner_select ON assessment_responses FOR SELECT USING (
        EXISTS (SELECT 1 FROM assessment_attempts a WHERE a.id = attempt_id AND a.user_id = auth.uid()))""")
    # No user-facing policies at all on these: only the server role can touch them.
    for t in ("user_roles", "audit_logs", "diagnostic_questions"):
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
    # Audit log is append-only even for the application role.
    op.execute("REVOKE UPDATE, DELETE ON audit_logs FROM PUBLIC")
    op.execute("CREATE INDEX IF NOT EXISTS ix_docs_user_created ON generated_documents (user_id, created_at DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_jobs_user_status ON processing_jobs (user_id, status)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_materials_user_created ON study_materials (user_id, created_at DESC)")


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in OWNED:
        op.execute(f"DROP POLICY IF EXISTS {t}_owner_select ON {t}")
        op.execute(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY")
    op.execute("DROP POLICY IF EXISTS users_self_select ON users")
    op.execute("DROP POLICY IF EXISTS responses_owner_select ON assessment_responses")
