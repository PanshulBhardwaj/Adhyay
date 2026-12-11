from __future__ import annotations

import os
import shutil
import tempfile
import time
import uuid

_TMP = tempfile.mkdtemp(prefix="adhyay_test_")
os.environ.update({
    "ENVIRONMENT": "test",
    "DATABASE_URL": f"sqlite:///{_TMP}/test.db",
    "SUPABASE_JWT_SECRET": "test-secret-not-for-production-0123456789abcdef",
    "STORAGE_BACKEND": "local",
    "LOCAL_STORAGE_ROOT": f"{_TMP}/storage",
    "CELERY_TASK_ALWAYS_EAGER": "true",
    "LLM_PROVIDER": "disabled",
    "EMAIL_BACKEND": "console",
})
if shutil.which("google-chrome") and "PLAYWRIGHT_CHROMIUM_EXECUTABLE" not in os.environ:
    os.environ["PLAYWRIGHT_CHROMIUM_EXECUTABLE"] = shutil.which("google-chrome")

import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402

from app.core import rate_limit  # noqa: E402
from app.core.db import Base, session_factory, set_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import User  # noqa: E402
from app.modules.diagnostic.service import seed_question_bank  # noqa: E402
from app.storage.backend import set_storage  # noqa: E402


def _engine():
    eng = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")
    return eng


@pytest.fixture(autouse=True)
def fresh_db():
    eng = _engine()
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    set_engine(eng)
    set_storage(None)
    rate_limit.reset_memory()
    with session_factory()() as db:
        seed_question_bank(db)
    yield
    eng.dispose()


@pytest.fixture
def client():
    return TestClient(create_app())


def make_token(user_id: uuid.UUID | None = None, email: str | None = None, exp_offset: int = 3600, **extra) -> str:
    uid = user_id or uuid.uuid4()
    payload = {"sub": str(uid), "email": email or f"{uid.hex[:8]}@example.com", "aud": "authenticated",
               "exp": int(time.time()) + exp_offset, "role": "authenticated", **extra}
    return jwt.encode(payload, os.environ["SUPABASE_JWT_SECRET"], algorithm="HS256")


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def student(client):
    """An adult student who has passed the consent gate."""
    uid = uuid.uuid4()
    tok = make_token(uid)
    r = client.post("/api/v1/consent", headers=auth(tok), json={
        "age_band": "adult", "accept_terms": True, "accept_privacy_policy": True, "accept_ai_processing": True})
    assert r.status_code == 200, r.text
    client.put("/api/v1/me/student-profile", headers=auth(tok), json={
        "exam_target": "both", "academic_level": "class_12", "preparation_stage": "mid_syllabus"})
    return {"id": uid, "token": tok, "h": auth(tok)}


@pytest.fixture
def other_student(client):
    uid = uuid.uuid4()
    tok = make_token(uid)
    client.post("/api/v1/consent", headers=auth(tok), json={
        "age_band": "adult", "accept_terms": True, "accept_privacy_policy": True, "accept_ai_processing": True})
    return {"id": uid, "token": tok, "h": auth(tok)}


def get_user(uid: uuid.UUID) -> User | None:
    with session_factory()() as db:
        return db.get(User, uid)
