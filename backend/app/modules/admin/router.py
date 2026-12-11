"""Admin endpoints — server-side role check from the user_roles table; 404 for everyone else.
Admins see aggregate operational data only, never document contents or answers."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import CurrentUser, require_admin
from app.models import GeneratedDocument, ProcessingJob, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def stats(_: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    jobs = dict(db.execute(select(ProcessingJob.status, func.count()).group_by(ProcessingJob.status)).all())
    failures = dict(db.execute(select(ProcessingJob.stage, func.count()).where(ProcessingJob.status == "failed")
                               .group_by(ProcessingJob.stage)).all())
    tokens = db.execute(select(func.coalesce(func.sum(ProcessingJob.llm_input_tokens), 0),
                               func.coalesce(func.sum(ProcessingJob.llm_output_tokens), 0),
                               func.avg(ProcessingJob.duration_seconds))).one()
    return {"users": db.scalar(select(func.count()).select_from(User)),
            "documents": db.scalar(select(func.count()).select_from(GeneratedDocument)),
            "jobs_by_status": jobs, "failures_by_stage": failures,
            "llm_tokens": {"input": tokens[0], "output": tokens[1]},
            "avg_job_seconds": round(tokens[2], 1) if tokens[2] else None}
