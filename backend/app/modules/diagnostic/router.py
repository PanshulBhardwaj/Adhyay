from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.db import get_db
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_owned, require_processing_allowed
from app.models import AssessmentAttempt, AssessmentResponse
from app.modules.diagnostic.question_bank import BANK_VERSION, QUESTIONS, QUESTIONS_BY_ID, public_view
from app.modules.diagnostic.scoring import RawResponse, grade
from app.modules.diagnostic.service import create_profile_from_attempt
from app.modules.profiles.router import profile_out

router = APIRouter(prefix="/assessments", tags=["assessments"])


class ResponseIn(BaseModel):
    selected: list[str] | None = Field(default=None, max_length=8)
    value: float | None = Field(default=None, ge=-1e9, le=1e9)
    acknowledged: bool | None = None
    confidence: int | None = Field(default=None, ge=1, le=5)
    time_taken_ms: int = Field(ge=0, le=3_600_000)
    attempts: int = Field(default=1, ge=1, le=50)

    @field_validator("selected")
    @classmethod
    def _short_ids(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and any(len(s) > 4 for s in v):
            raise ValueError("invalid option id")
        return v


def _attempt_out(db: Session, a: AssessmentAttempt) -> dict[str, Any]:
    answered = db.scalar(select(func.count()).select_from(AssessmentResponse).where(AssessmentResponse.attempt_id == a.id)) or 0
    return {"id": str(a.id), "status": a.status, "started_at": a.started_at, "completed_at": a.completed_at,
            "bank_version": a.bank_version, "answered": answered, "total": len(QUESTIONS)}


@router.get("")
def list_attempts(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    rows = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == current.id)
                      .order_by(AssessmentAttempt.started_at.desc())).all()
    return [_attempt_out(db, a) for a in rows]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("assessment_start", 10, 3600))])
def start_attempt(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    existing = db.scalar(select(AssessmentAttempt).where(AssessmentAttempt.user_id == current.id,
                                                         AssessmentAttempt.status == "in_progress"))
    attempt = existing or AssessmentAttempt(user_id=current.id, bank_version=BANK_VERSION)
    if not existing:
        db.add(attempt)
        audit(db, current.id, "assessment.start", "assessment_attempt", attempt.id)
        db.commit()
    saved = db.scalars(select(AssessmentResponse.question_id).where(AssessmentResponse.attempt_id == attempt.id)).all()
    return {**_attempt_out(db, attempt), "questions": [public_view(q) for q in QUESTIONS], "answered_ids": list(saved)}


@router.put("/{attempt_id}/responses/{question_id}")
def save_response(attempt_id: uuid.UUID, question_id: str, body: ResponseIn,
                  current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    attempt = get_owned(db, AssessmentAttempt, attempt_id, current.id)
    if attempt.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, "This assessment has already been submitted")
    q = QUESTIONS_BY_ID.get(question_id)
    if q is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown question")
    if q["type"] in ("single", "multi"):
        if not body.selected:
            raise HTTPException(422, "Select an option")
        if q["type"] == "single" and len(body.selected) != 1:
            raise HTTPException(422, "Select exactly one option")
        answer = {"selected": body.selected}
    elif q["type"] == "numeric":
        if body.value is None:
            raise HTTPException(422, "Enter a number")
        answer = {"value": body.value}
    else:
        answer = {"acknowledged": True}

    g = grade(RawResponse(question_id, answer, body.time_taken_ms, body.confidence, body.attempts))
    row = db.scalar(select(AssessmentResponse).where(AssessmentResponse.attempt_id == attempt.id,
                                                    AssessmentResponse.question_id == question_id))
    row = row or AssessmentResponse(attempt_id=attempt.id, question_id=question_id, answer={}, time_taken_ms=0)
    row.answer, row.confidence, row.time_taken_ms, row.attempts = answer, body.confidence, body.time_taken_ms, body.attempts
    row.correctness, row.error_category = g.correctness, g.error_category
    db.add(row)
    db.commit()
    # Correctness is deliberately NOT returned mid-assessment.
    return {"saved": True}


@router.post("/{attempt_id}/submit", dependencies=[Depends(rate_limit("assessment_submit", 10, 3600))])
def submit_attempt(attempt_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    attempt = get_owned(db, AssessmentAttempt, attempt_id, current.id)
    if attempt.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, "Already submitted")
    answered = db.scalar(select(func.count()).select_from(AssessmentResponse).where(AssessmentResponse.attempt_id == attempt.id)) or 0
    if answered < 8:
        raise HTTPException(422, "Please answer at least 8 questions so the profile has enough evidence.")
    profile = create_profile_from_attempt(db, attempt)
    audit(db, current.id, "assessment.submit", "assessment_attempt", attempt.id, profile_version=profile.version)
    db.commit()
    return profile_out(profile)


@router.get("/{attempt_id}/review")
def review_attempt(attempt_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    """After submission, the student can see correct answers and the reasoning."""
    attempt = get_owned(db, AssessmentAttempt, attempt_id, current.id)
    if attempt.status != "completed":
        raise HTTPException(status.HTTP_409_CONFLICT, "Submit the assessment first")
    rows = {r.question_id: r for r in db.scalars(select(AssessmentResponse).where(AssessmentResponse.attempt_id == attempt.id))}
    out = []
    for q in QUESTIONS:
        if q["type"] == "study":
            continue
        r = rows.get(q["id"])
        out.append({**public_view(q), "your_answer": r.answer if r else None,
                    "correctness": r.correctness if r else None, "error_category": r.error_category if r else None,
                    "correct_answer": q["answer"].get("correct", q["answer"].get("value")), "explanation": q["worked"]})
    return out
