"""Study materials (uploads), generation jobs and generated documents. Every route verifies ownership."""
from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.config import get_settings
from app.core.db import get_db
from app.core.rate_limit import rate_limit
from app.core.security import CurrentUser, get_owned, require_processing_allowed
from app.models import GeneratedDocument, LearningProfile, ProcessingJob, StudyMaterial
from app.models.base import utcnow
from app.modules.jobs.pipeline import STAGES
from app.modules.jobs.worker import enqueue_generation
from app.modules.materials.validation import UploadRejected, validate_pdf
from app.storage.backend import get_storage, new_key

router = APIRouter(tags=["materials"])


def _material_out(m: StudyMaterial) -> dict:
    return {"id": str(m.id), "subject": m.subject, "chapter": m.chapter, "exam_target": m.exam_target,
            "filename": m.display_filename, "size_bytes": m.size_bytes, "page_count": m.page_count,
            "processing_status": m.processing_status, "created_at": m.created_at}


def _doc_out(db: Session, d: GeneratedDocument) -> dict:
    m = db.get(StudyMaterial, d.material_id)
    p = db.get(LearningProfile, d.learning_profile_id)
    job = db.scalar(select(ProcessingJob).where(ProcessingJob.document_id == d.id).order_by(ProcessingJob.created_at.desc()))
    return {"id": str(d.id), "title": d.title, "material_id": str(d.material_id), "subject": m.subject if m else None,
            "chapter": m.chapter if m else None, "exam_target": m.exam_target if m else None,
            "original_available": bool(m and m.deleted_at is None), "profile_version": p.version if p else None,
            "generation_status": d.generation_status, "validation_status": d.validation_status, "created_at": d.created_at,
            "job_id": str(job.id) if job else None,
            "validation_summary": {"questions": (d.validation_report or {}).get("questions", {}).get("accepted"),
                                   "warnings": (d.validation_report or {}).get("content", {}).get("coverage_missing", [])}}


def _job_out(j: ProcessingJob) -> dict:
    return {"id": str(j.id), "status": j.status, "stage": j.stage, "stages": STAGES,
            "completed_stages": (j.progress_metadata or {}).get("completed_stages", []),
            "error": j.error_metadata and {"code": j.error_metadata.get("code"), "message": j.error_metadata.get("message"),
                                           "stage": j.error_metadata.get("stage")},
            "document_id": str(j.document_id) if j.document_id else None, "updated_at": j.updated_at}


def _pdf_response(data: bytes, filename: str) -> Response:
    safe = filename.encode("ascii", "ignore").decode() or "document.pdf"
    return Response(data, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="{safe}"', "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff"})


@router.post("/materials", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("upload", 20, 3600))])
async def upload_material(
    subject: Literal["physics", "chemistry", "mathematics"] = Form(...),
    chapter: str = Form(..., min_length=2, max_length=120),
    exam_target: Literal["main", "advanced", "both"] = Form(...),
    file: UploadFile = File(...),
    current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db),
):
    s = get_settings()
    data = await file.read(s.max_upload_bytes + 1)
    try:
        v = validate_pdf(data, file.filename, file.content_type)
    except UploadRejected as exc:
        audit(db, current.id, "upload.rejected", "study_material", None, code=exc.code)
        db.commit()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, {"code": exc.code, "message": exc.message}) from exc
    key = new_key(current.id, "originals")
    get_storage().put(key, data)
    m = StudyMaterial(user_id=current.id, subject=subject, chapter=" ".join(chapter.split()), exam_target=exam_target,
                      display_filename=v.display_filename, original_file_path=key, sha256=v.sha256,
                      size_bytes=v.size_bytes, page_count=v.page_count, processing_status="uploaded")
    db.add(m)
    audit(db, current.id, "upload.accepted", "study_material", m.id, pages=v.page_count, size=v.size_bytes)
    db.commit()
    return {**_material_out(m), "likely_scanned": v.likely_scanned}


@router.get("/materials")
def list_materials(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    rows = db.scalars(select(StudyMaterial).where(StudyMaterial.user_id == current.id, StudyMaterial.deleted_at.is_(None))
                      .order_by(StudyMaterial.created_at.desc())).all()
    return [_material_out(m) for m in rows]


@router.get("/materials/{material_id}")
def get_material(material_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    return _material_out(get_owned(db, StudyMaterial, material_id, current.id))


@router.get("/materials/{material_id}/download")
def download_original(material_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    m = get_owned(db, StudyMaterial, material_id, current.id)
    storage = get_storage()
    audit(db, current.id, "download.original", "study_material", m.id)
    db.commit()
    url = storage.signed_url(m.original_file_path, m.display_filename)
    if url:
        return {"url": url, "expires_in": get_settings().signed_url_ttl_seconds}
    return _pdf_response(storage.get(m.original_file_path), m.display_filename)


@router.delete("/materials/{material_id}")
def delete_material(material_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    """Deletes the original upload, its extracted text and every document generated from it."""
    m = get_owned(db, StudyMaterial, material_id, current.id)
    storage = get_storage()
    storage.delete(m.original_file_path)
    for f in ((m.extracted or {}).get("extraction", {}) or {}).get("figures", []):
        storage.delete(f["key"])
    for d in db.scalars(select(GeneratedDocument).where(GeneratedDocument.material_id == m.id)):
        if d.output_file_path:
            storage.delete(d.output_file_path)
        db.delete(d)
    m.extracted = None
    m.deleted_at = utcnow()
    audit(db, current.id, "material.deleted", "study_material", m.id)
    db.commit()
    return {"deleted": True}


@router.post("/materials/{material_id}/generate", status_code=status.HTTP_202_ACCEPTED,
             dependencies=[Depends(rate_limit("generate", 8, 3600))])
def start_generation(material_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    m = get_owned(db, StudyMaterial, material_id, current.id)
    profile = db.scalar(select(LearningProfile).where(LearningProfile.user_id == current.id)
                        .order_by(LearningProfile.version.desc()).limit(1))
    if profile is None:
        raise HTTPException(409, {"code": "no_profile", "message": "Complete the diagnostic assessment first."})
    running = db.scalar(select(ProcessingJob).where(ProcessingJob.user_id == current.id,
                                                    ProcessingJob.status.in_(("queued", "running"))))
    if running:
        raise HTTPException(409, {"code": "busy", "message": "A document is already being generated. Please wait for it to finish."})
    doc = GeneratedDocument(user_id=current.id, material_id=m.id, learning_profile_id=profile.id,
                            title=f"{m.chapter} — personalised study document")
    db.add(doc)
    db.flush()
    job = ProcessingJob(user_id=current.id, material_id=m.id, document_id=doc.id, job_type="generate_document",
                        stage="upload_received", progress_metadata={"completed_stages": []})
    db.add(job)
    m.processing_status = "processing"
    audit(db, current.id, "document.requested", "generated_document", doc.id, profile_version=profile.version)
    db.commit()
    enqueue_generation(job.id)
    db.refresh(job)
    return _job_out(job)


@router.get("/jobs/{job_id}")
def get_job(job_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    return _job_out(get_owned(db, ProcessingJob, job_id, current.id))


@router.post("/jobs/{job_id}/retry", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(rate_limit("retry", 6, 3600))])
def retry_job(job_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    job = get_owned(db, ProcessingJob, job_id, current.id)
    if job.status != "failed":
        raise HTTPException(409, "Only failed jobs can be retried")
    if job.attempt_count >= 4:
        raise HTTPException(409, "This document has failed several times. Please try a different PDF or contact support.")
    job.status, job.stage, job.error_metadata = "queued", "upload_received", None
    job.progress_metadata = {"completed_stages": []}
    db.commit()
    enqueue_generation(job.id)
    db.refresh(job)
    return _job_out(job)


@router.get("/documents")
def list_documents(current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    rows = db.scalars(select(GeneratedDocument).where(GeneratedDocument.user_id == current.id, GeneratedDocument.deleted_at.is_(None))
                      .order_by(GeneratedDocument.created_at.desc())).all()
    return [_doc_out(db, d) for d in rows]


@router.get("/documents/{doc_id}")
def get_document(doc_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    d = get_owned(db, GeneratedDocument, doc_id, current.id)
    out = _doc_out(db, d)
    out["teaching_plan"] = {k: d.teaching_plan.get(k) for k in ("primary", "secondary", "style_directives", "sequence")} if d.teaching_plan else None
    return out


@router.get("/documents/{doc_id}/download")
def download_document(doc_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    d = get_owned(db, GeneratedDocument, doc_id, current.id)
    if d.generation_status != "ready" or not d.output_file_path:
        raise HTTPException(409, "This document isn't ready yet")
    storage = get_storage()
    fname = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in d.title)[:80].strip() + ".pdf"
    audit(db, current.id, "download.generated", "generated_document", d.id)
    db.commit()
    url = storage.signed_url(d.output_file_path, fname)
    if url:
        return {"url": url, "expires_in": get_settings().signed_url_ttl_seconds}
    return _pdf_response(storage.get(d.output_file_path), fname)


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: uuid.UUID, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    d = get_owned(db, GeneratedDocument, doc_id, current.id)
    if d.output_file_path:
        get_storage().delete(d.output_file_path)
    d.output_file_path, d.content, d.deleted_at = None, None, utcnow()
    audit(db, current.id, "document.deleted", "generated_document", d.id)
    db.commit()
    return {"deleted": True}
