"""Dashboard summary — every number is computed from stored records. Nothing is estimated or invented;
when there is no data the field is null/empty and the UI shows an empty state."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import CurrentUser, require_processing_allowed
from app.models import (
    AssessmentAttempt, GeneratedDocument, GeneratedQuestion, LearningProfile, PracticeAttempt, StudyMaterial,
)
from app.models.base import utcnow
from app.modules.diagnostic.question_bank import DIMENSIONS
from app.modules.profiles.router import profile_out

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(period_days: int = Query(default=90, ge=7, le=365),
            current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    uid = current.id
    since = utcnow() - timedelta(days=period_days)
    profiles = db.scalars(select(LearningProfile).where(LearningProfile.user_id == uid).order_by(LearningProfile.version)).all()
    latest = profiles[-1] if profiles else None
    previous = profiles[-2] if len(profiles) > 1 else None

    # Chapter mastery from real practice answers only.
    rows = db.execute(
        select(GeneratedQuestion.question_content, PracticeAttempt.is_correct, PracticeAttempt.created_at)
        .join(PracticeAttempt, PracticeAttempt.question_id == GeneratedQuestion.id)
        .where(PracticeAttempt.user_id == uid)).all()
    per_chapter: dict[tuple[str, str], list[bool]] = defaultdict(list)
    active_days: set[str] = set()
    period_attempts = []
    for content, ok, ts in rows:
        per_chapter[(content.get("subject", ""), content.get("chapter", ""))].append(ok)
        active_days.add(ts.date().isoformat())
        if ts.replace(tzinfo=ts.tzinfo or since.tzinfo) >= since:
            period_attempts.append(ok)
    mastery = [{"subject": s, "chapter": c, "attempted": len(v), "correct": sum(v),
                "accuracy": round(100 * sum(v) / len(v), 1)} for (s, c), v in per_chapter.items()]
    mastery.sort(key=lambda m: m["accuracy"])

    attempts = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == uid)
                          .order_by(AssessmentAttempt.started_at.desc()).limit(10)).all()
    for a in attempts:
        active_days.add(a.started_at.date().isoformat())
    for m in db.scalars(select(StudyMaterial.created_at).where(StudyMaterial.user_id == uid)):
        active_days.add(m.date().isoformat())

    docs = db.scalars(select(GeneratedDocument).where(GeneratedDocument.user_id == uid, GeneratedDocument.deleted_at.is_(None))
                      .order_by(GeneratedDocument.created_at.desc()).limit(5)).all()

    change = None
    if latest and previous:
        change = {d: round(latest.dimension_scores[d] - previous.dimension_scores.get(d, 0), 1) for d in DIMENSIONS}

    recommended = None
    if latest:
        focus = latest.primary_focus
        weakest_chapter = mastery[0] if mastery and mastery[0]["attempted"] >= 3 else None
        technique = next((r for r in latest.recommendations if r["priority"] in ("primary", "general")), None)
        recommended = {"focus_dimension": focus, "focus_name": DIMENSIONS.get(focus or "", None),
                       "chapter": weakest_chapter, "technique": technique}

    return {
        "profile": profile_out(latest, include_evidence=False) if latest else None,
        "profile_change_since_previous": change,
        "practice": {"period_days": period_days, "answered": len(period_attempts),
                     "accuracy": round(100 * sum(period_attempts) / len(period_attempts), 1) if period_attempts else None},
        "chapter_mastery": mastery,
        "recent_assessments": [{"id": str(a.id), "title": "Diagnostic assessment", "status": a.status,
                                "started_at": a.started_at, "completed_at": a.completed_at} for a in attempts],
        "recent_documents": [{"id": str(d.id), "title": d.title, "status": d.generation_status, "created_at": d.created_at} for d in docs],
        "active_days": sorted(active_days)[-120:],
        "recommended": recommended,
    }
