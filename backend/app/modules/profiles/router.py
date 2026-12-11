from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_owned, require_processing_allowed
from app.models import LearningProfile
from app.modules.diagnostic.question_bank import DIMENSIONS
from app.modules.profiles.explainer import explain_profile

router = APIRouter(prefix="/profiles", tags=["profiles"])

DISCLAIMER = ("This is a provisional educational performance profile based on one short assessment. "
              "It is not a psychological classification and it will change as you practise.")


def profile_out(p: LearningProfile, include_evidence: bool = True) -> dict[str, Any]:
    out = {
        "id": str(p.id), "version": p.version, "created_at": p.created_at, "scoring_version": p.scoring_version,
        "dimension_scores": p.dimension_scores, "dimension_names": DIMENSIONS,
        "primary_focus": p.primary_focus, "secondary_focus": p.secondary_focus, "strengths": p.strengths,
        "recommendations": p.recommendations, "assessment_confidence": p.assessment_confidence,
        "disclaimer": DISCLAIMER,
    }
    if include_evidence:
        out["evidence"] = p.evidence
    return out


@router.get("")
def list_versions(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    rows = db.scalars(select(LearningProfile).where(LearningProfile.user_id == current.id)
                      .order_by(LearningProfile.version.desc())).all()
    return [profile_out(p, include_evidence=False) for p in rows]


@router.get("/current")
def current_profile(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    p = db.scalar(select(LearningProfile).where(LearningProfile.user_id == current.id)
                  .order_by(LearningProfile.version.desc()).limit(1))
    if p is None:
        raise HTTPException(404, "No learning profile yet — complete the assessment first.")
    return profile_out(p)


@router.get("/{profile_id}")
def get_profile(profile_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    return profile_out(get_owned(db, LearningProfile, profile_id, current.id))


@router.post("/{profile_id}/explain", dependencies=[Depends(rate_limit("explain", 20, 3600))])
def explain(profile_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    p = get_owned(db, LearningProfile, profile_id, current.id)
    return explain_profile(p)
