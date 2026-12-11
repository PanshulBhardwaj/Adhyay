from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import CurrentUser, get_current_user, has_role
from app.models import GuardianConsentRequest, LearningProfile, StudentProfile

router = APIRouter(tags=["onboarding"])


class StudentProfileIn(BaseModel):
    exam_target: Literal["main", "advanced", "both"]
    academic_level: Literal["class_11", "class_12", "dropper", "other"]
    preparation_stage: Literal["starting", "building_basics", "mid_syllabus", "revision", "final_months"]
    # Optional, only preferences that change the generated material.
    preferences: dict[Literal["solution_detail", "diagram_density"], Literal["concise", "standard", "detailed", "low", "high"]] = Field(default_factory=dict)


@router.get("/me")
def me(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    has_profile = db.scalar(select(LearningProfile.id).where(LearningProfile.user_id == current.id).limit(1)) is not None
    pending_guardian = db.scalar(select(GuardianConsentRequest.id).where(
        GuardianConsentRequest.user_id == current.id, GuardianConsentRequest.used_at.is_(None)).limit(1)) is not None
    return {
        "id": str(current.id), "email": current.email, "age_band": current.user.age_band,
        "processing_allowed": current.user.processing_allowed, "guardian_consent_pending": pending_guardian,
        "onboarded": sp is not None, "has_learning_profile": has_profile,
        "is_admin": has_role(db, current.id, "admin"),
        "student_profile": None if sp is None else {
            "exam_target": sp.exam_target, "academic_level": sp.academic_level,
            "preparation_stage": sp.preparation_stage, "preferences": sp.preferences},
    }


@router.put("/me/student-profile")
def upsert_student_profile(body: StudentProfileIn, current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    # Note: there is intentionally no `role` or `is_admin` field here or anywhere a user can write.
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id)) or StudentProfile(user_id=current.id)
    sp.exam_target, sp.academic_level, sp.preparation_stage = body.exam_target, body.academic_level, body.preparation_stage
    sp.preferences = dict(body.preferences)
    db.add(sp)
    db.commit()
    return {"saved": True}
