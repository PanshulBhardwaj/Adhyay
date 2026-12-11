"""Consent, age assurance, guardian (parental) consent, data export and deletion.

Design (requires legal review before launch — see docs/compliance.md):
* Signup collects email + password only. No DOB, no age question in the signup form.
* Before any assessment answers, uploads or generation are processed, the student passes a
  consent gate. There they declare an age band (not a birth date). Under-18 users — "children"
  under India's DPDP Act — cannot proceed until a parent/guardian gives consent through a
  single-use, expiring link sent to the guardian's email.
* Consent records are append-only and versioned. Withdrawal immediately stops processing.
* This email-link flow is a baseline; counsel must confirm whether it is "verifiable" enough for
  each launch jurisdiction (e.g. DPDP Rules, COPPA for any US users under 13).
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.config import get_settings
from app.core.db import get_db
from app.core.email import send_transactional
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_current_user
from app.models import (
    AssessmentAttempt, AssessmentResponse, ConsentRecord, GeneratedDocument, GeneratedQuestion,
    GuardianConsentRequest, LearningProfile, PracticeAttempt, ProcessingJob, StudentProfile, StudyMaterial, User,
)
from app.models.base import utcnow
from app.storage.backend import get_storage

router = APIRouter(tags=["privacy"])

CONSENT_VERSION = "2026-12-v1"
REQUIRED_CONSENTS = ("terms", "privacy_policy", "ai_processing")


class ConsentDeclaration(BaseModel):
    age_band: Literal["under_18", "adult"]
    accept_terms: bool
    accept_privacy_policy: bool
    accept_ai_processing: bool
    guardian_email: EmailStr | None = None
    consent_version: str = Field(default=CONSENT_VERSION, max_length=16)


class GuardianDecision(BaseModel):
    decision: Literal["grant", "deny"]
    guardian_confirms_relationship: bool


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _mask(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:2]}***@{domain}"


def _record(db: Session, user_id, ctype: str, status_: str, actor: str = "user", **meta) -> None:
    db.add(ConsentRecord(user_id=user_id, consent_type=ctype, consent_version=CONSENT_VERSION,
                         status=status_, actor=actor, metadata_=meta))


@router.get("/consent")
def consent_status(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == current.id)
                      .order_by(ConsentRecord.timestamp.desc())).all()
    latest: dict[str, dict] = {}
    for r in rows:
        latest.setdefault(r.consent_type, {"status": r.status, "version": r.consent_version, "actor": r.actor,
                                           "timestamp": r.timestamp})
    return {"current_version": CONSENT_VERSION, "age_band": current.user.age_band,
            "processing_allowed": current.user.processing_allowed, "consents": latest}


@router.post("/consent", dependencies=[Depends(rate_limit("consent", 10, 3600))])
def declare_consent(body: ConsentDeclaration, current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.consent_version != CONSENT_VERSION:
        raise HTTPException(409, "The policies have been updated. Please review the latest version.")
    if not (body.accept_terms and body.accept_privacy_policy and body.accept_ai_processing):
        raise HTTPException(422, "All three consents are needed to use personalised features.")
    user = current.user
    user.age_band = body.age_band
    if body.age_band == "adult":
        for c in REQUIRED_CONSENTS:
            _record(db, user.id, c, "granted")
        user.processing_allowed = True
        audit(db, user.id, "consent.granted", "user", user.id, age_band="adult")
        db.commit()
        return {"processing_allowed": True, "guardian_consent_pending": False}

    if not body.guardian_email:
        raise HTTPException(422, "A parent or guardian's email is required for students under 18.")
    if body.guardian_email.lower() == current.email:
        raise HTTPException(422, "The guardian email must be different from your own.")
    # Student's own acknowledgement is recorded as pending until the guardian decides.
    for c in REQUIRED_CONSENTS:
        _record(db, user.id, c, "pending", actor="user")
    db.execute(delete(GuardianConsentRequest).where(GuardianConsentRequest.user_id == user.id,
                                                    GuardianConsentRequest.used_at.is_(None)))
    token = secrets.token_urlsafe(32)
    s = get_settings()
    db.add(GuardianConsentRequest(user_id=user.id, guardian_email=str(body.guardian_email).lower(),
                                  token_hash=_hash(token), expires_at=utcnow() + timedelta(hours=s.guardian_token_ttl_hours)))
    user.processing_allowed = False
    audit(db, user.id, "consent.guardian_requested", "user", user.id)
    db.commit()
    link = f"{s.frontend_origin}/guardian/consent?token={token}"
    send_transactional(
        str(body.guardian_email),
        "Consent request: your child's Adhyay study account",
        (f"A student ({_mask(current.email)}) has asked to use Adhyay, a JEE study tool, and named you as their parent or guardian.\n\n"
         "Adhyay processes their assessment answers and the study PDFs they upload to create personalised study material. "
         "It does not show advertising and does not use their documents to train AI models.\n\n"
         f"Review and decide here (link expires in {s.guardian_token_ttl_hours} hours):\n{link}\n\n"
         "If you do not recognise this request, ignore this email and no processing will take place."),
    )
    return {"processing_allowed": False, "guardian_consent_pending": True}


@router.get("/guardian/consent/{token}", dependencies=[Depends(rate_limit("guardian_view", 30, 3600))])
def guardian_view(token: str, db: Session = Depends(get_db)):
    req = db.scalar(select(GuardianConsentRequest).where(GuardianConsentRequest.token_hash == _hash(token)))
    if req is None or req.used_at is not None or req.expires_at.replace(tzinfo=req.expires_at.tzinfo or utcnow().tzinfo) < utcnow():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This link is invalid or has expired.")
    student = db.get(User, req.user_id)
    return {"student": _mask(student.email) if student else "unknown", "consent_version": CONSENT_VERSION,
            "data_processed": ["Diagnostic assessment answers and timings", "Study PDFs the student uploads",
                               "Generated study documents and practice answers"],
            "not_done": ["No advertising or profiling for advertising", "No sale of data",
                         "Uploaded documents are not used to train AI models"],
            "rights": "You can withdraw consent or request deletion at any time by emailing the privacy contact in the privacy policy."}


@router.post("/guardian/consent/{token}", dependencies=[Depends(rate_limit("guardian_decide", 10, 3600))])
def guardian_decide(token: str, body: GuardianDecision, db: Session = Depends(get_db)):
    req = db.scalar(select(GuardianConsentRequest).where(GuardianConsentRequest.token_hash == _hash(token)).with_for_update())
    if req is None or req.used_at is not None or req.expires_at.replace(tzinfo=req.expires_at.tzinfo or utcnow().tzinfo) < utcnow():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This link is invalid or has expired.")
    if not body.guardian_confirms_relationship:
        raise HTTPException(422, "Please confirm you are the student's parent or legal guardian.")
    req.used_at, req.decision = utcnow(), body.decision
    user = db.get(User, req.user_id)
    granted = body.decision == "grant"
    for c in REQUIRED_CONSENTS:
        _record(db, req.user_id, c, "granted" if granted else "withdrawn", actor="guardian")
    if user:
        user.processing_allowed = granted
    audit(db, None, f"consent.guardian_{body.decision}", "user", req.user_id)
    db.commit()
    return {"recorded": True, "decision": body.decision}


@router.post("/consent/withdraw")
def withdraw(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    for c in REQUIRED_CONSENTS:
        _record(db, current.id, c, "withdrawn")
    current.user.processing_allowed = False
    audit(db, current.id, "consent.withdrawn", "user", current.id)
    db.commit()
    return {"processing_allowed": False}


@router.get("/me/export", dependencies=[Depends(rate_limit("export", 5, 3600))])
def export_data(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = current.id
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == uid))
    attempts = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == uid)).all()
    audit(db, uid, "privacy.export", "user", uid)
    db.commit()
    return {
        "account": {"email": current.email, "created_at": current.user.created_at, "age_band": current.user.age_band},
        "student_profile": None if not sp else {"exam_target": sp.exam_target, "academic_level": sp.academic_level,
                                               "preparation_stage": sp.preparation_stage, "preferences": sp.preferences},
        "assessments": [{"id": str(a.id), "status": a.status, "started_at": a.started_at, "responses": [
            {"question_id": r.question_id, "answer": r.answer, "correctness": r.correctness, "confidence": r.confidence,
             "time_taken_ms": r.time_taken_ms}
            for r in db.scalars(select(AssessmentResponse).where(AssessmentResponse.attempt_id == a.id))]} for a in attempts],
        "learning_profiles": [{"version": p.version, "created_at": p.created_at, "scores": p.dimension_scores,
                               "primary_focus": p.primary_focus, "secondary_focus": p.secondary_focus}
                              for p in db.scalars(select(LearningProfile).where(LearningProfile.user_id == uid))],
        "materials": [{"id": str(m.id), "subject": m.subject, "chapter": m.chapter, "filename": m.display_filename,
                       "uploaded": m.created_at} for m in db.scalars(select(StudyMaterial).where(StudyMaterial.user_id == uid))],
        "consents": [{"type": c.consent_type, "status": c.status, "version": c.consent_version, "actor": c.actor,
                      "timestamp": c.timestamp} for c in db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == uid))],
    }


def purge_user_files(db: Session, user_id) -> int:
    storage, n = get_storage(), 0
    for m in db.scalars(select(StudyMaterial).where(StudyMaterial.user_id == user_id)):
        storage.delete(m.original_file_path)
        n += 1
    for d in db.scalars(select(GeneratedDocument).where(GeneratedDocument.user_id == user_id)):
        if d.output_file_path:
            storage.delete(d.output_file_path)
            n += 1
    return n


class DeleteAccountIn(BaseModel):
    confirm: Literal["DELETE MY ACCOUNT"]


@router.delete("/me", dependencies=[Depends(rate_limit("delete_account", 3, 3600))])
def delete_account(body: DeleteAccountIn, current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = current.id
    files = purge_user_files(db, uid)
    for model in (PracticeAttempt, GeneratedQuestion, ProcessingJob, GeneratedDocument, StudyMaterial,
                  LearningProfile, StudentProfile, GuardianConsentRequest, ConsentRecord):
        db.execute(delete(model).where(model.user_id == uid))
    attempt_ids = db.scalars(select(AssessmentAttempt.id).where(AssessmentAttempt.user_id == uid)).all()
    if attempt_ids:
        db.execute(delete(AssessmentResponse).where(AssessmentResponse.attempt_id.in_(attempt_ids)))
    db.execute(delete(AssessmentAttempt).where(AssessmentAttempt.user_id == uid))
    db.execute(delete(User).where(User.id == uid))
    audit(db, None, "privacy.account_deleted", "user", uid, files_deleted=files)
    db.commit()
    s = get_settings()
    auth_deleted = False
    if s.supabase_url and s.supabase_service_role_key.get_secret_value():
        key = s.supabase_service_role_key.get_secret_value()
        r = httpx.delete(f"{s.supabase_url.rstrip('/')}/auth/v1/admin/users/{uid}",
                         headers={"authorization": f"Bearer {key}", "apikey": key}, timeout=15)
        auth_deleted = r.status_code < 300
    return {"deleted": True, "auth_account_deleted": auth_deleted}
