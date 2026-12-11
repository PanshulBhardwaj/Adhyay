from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AssessmentAttempt, AssessmentResponse, DiagnosticQuestion, LearningProfile
from app.models.base import utcnow
from app.modules.diagnostic.question_bank import BANK_VERSION, QUESTIONS, primary_dimension
from app.modules.diagnostic.scoring import RawResponse, score
from app.modules.recommendations.engine import recommend


def seed_question_bank(db: Session) -> None:
    """Idempotently sync the versioned bank into the database."""
    existing = {q.id: q for q in db.scalars(select(DiagnosticQuestion))}
    live_ids = {q["id"] for q in QUESTIONS}
    for q in QUESTIONS:
        row = existing.get(q["id"]) or DiagnosticQuestion(id=q["id"])
        row.bank_version = BANK_VERSION
        row.dimension = primary_dimension(q)
        row.question_type = q["type"]
        row.difficulty = q["difficulty"]
        row.position = q["position"]
        row.question_content = {"prompt": q["prompt"], "options": q["options"], "unit": q.get("unit"), "subject": q["subject"]}
        row.answer_data = q["answer"]
        row.scoring_metadata = {"weights": q["weights"], **q["meta"]}
        row.active = True
        db.add(row)
    for qid, row in existing.items():
        if qid not in live_ids:
            row.active = False
    db.commit()


def create_profile_from_attempt(db: Session, attempt: AssessmentAttempt) -> LearningProfile:
    rows = db.scalars(select(AssessmentResponse).where(AssessmentResponse.attempt_id == attempt.id)).all()
    raws = [RawResponse(r.question_id, r.answer, r.time_taken_ms, r.confidence, r.attempts) for r in rows]
    result = score(raws)
    evidence = result.evidence_json()
    recs = recommend(result.primary_focus, result.secondary_focus, result.strengths, evidence)
    next_version = (db.scalar(select(func.max(LearningProfile.version)).where(LearningProfile.user_id == attempt.user_id)) or 0) + 1
    profile = LearningProfile(
        user_id=attempt.user_id, attempt_id=attempt.id, version=next_version,
        scoring_version=result.scoring_version, dimension_scores=result.dimension_scores,
        primary_focus=result.primary_focus, secondary_focus=result.secondary_focus,
        strengths=result.strengths, recommendations=recs, evidence=evidence,
        assessment_confidence=result.assessment_confidence,
    )
    attempt.status = "completed"
    attempt.completed_at = utcnow()
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def latest_profile(db: Session, user_id: uuid.UUID) -> LearningProfile | None:
    return db.scalar(select(LearningProfile).where(LearningProfile.user_id == user_id)
                     .order_by(LearningProfile.version.desc()).limit(1))
