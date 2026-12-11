"""The generation pipeline (stages B–H). Runs in a background worker, never inside an HTTP request.

Each stage is persisted to processing_jobs.stage *before* it starts, so the progress the student sees
is the real stage the worker is in — no synthetic percentages."""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.db import session_factory
from app.llm.provider import LLMError, LLMNotConfigured, get_llm
from app.models import GeneratedDocument, GeneratedQuestion, LearningProfile, ProcessingJob, StudentProfile, StudyMaterial
from app.models.base import utcnow
from app.modules.extraction.extractor import extract_document
from app.modules.materials.isolation import IsolatedParseError
from app.modules.personalization.generator import generate_teaching_content
from app.modules.personalization.plan import build_plan
from app.modules.personalization.schemas import ChapterStructure
from app.modules.questions.generator import generate_questions
from app.modules.rendering.renderer import build_context, figure_data_uri, render_html, render_pdf
from app.modules.structuring.structurer import structure_chapter
from app.modules.validation.content_validator import validate_teaching_content
from app.storage.backend import get_storage, new_key
from sqlalchemy import select

log = logging.getLogger("adhyay.pipeline")

STAGES = ["upload_received", "extracting", "structuring", "applying_profile", "generating_explanations",
          "creating_questions", "validating", "rendering", "ready"]
TYPE_LABELS = {"mcq_single": "Single correct", "numerical_value": "Numerical value", "multi_correct": "One or more correct",
               "multi_concept": "Multi-concept"}


class PipelineError(Exception):
    def __init__(self, code: str, user_message: str) -> None:
        super().__init__(code)
        self.code, self.user_message = code, user_message


def _stage(db: Session, job: ProcessingJob, stage: str, **meta: Any) -> None:
    job.stage = stage
    job.progress_metadata = {**(job.progress_metadata or {}), "completed_stages": STAGES[: STAGES.index(stage)],
                             f"{stage}_started_at": utcnow().isoformat(), **meta}
    db.commit()


def _answer_text(q: dict[str, Any]) -> str:
    if q["correct_options"]:
        return "Answer: " + ", ".join(f"({o})" for o in q["correct_options"])
    unit = f" {q['answer_unit']}" if q.get("answer_unit") else ""
    return f"Answer: {q['numeric_answer']:g}{unit}"


def run_generation(job_id: uuid.UUID) -> None:
    db = session_factory()()
    start = time.monotonic()
    job = db.get(ProcessingJob, job_id)
    if job is None or job.status == "succeeded":
        db.close()
        return
    doc = db.get(GeneratedDocument, job.document_id)
    material = db.get(StudyMaterial, job.material_id)
    job.status, job.attempt_count, job.error_metadata = "running", job.attempt_count + 1, None
    doc.generation_status = "processing"
    db.commit()
    llm = None
    try:
        if material is None or material.deleted_at is not None or doc is None:
            raise PipelineError("missing_material", "The uploaded material is no longer available.")
        profile = db.get(LearningProfile, doc.learning_profile_id)
        if profile is None or profile.user_id != job.user_id or material.user_id != job.user_id:
            raise PipelineError("ownership", "This document could not be generated.")  # never cross users
        storage = get_storage()

        # B — extraction (cached on the material)
        _stage(db, job, "extracting")
        if not material.extracted:
            data = storage.get(material.original_file_path)
            ex = extract_document(data, material.user_id)
            if ex.ocr_unavailable_pages and len(ex.ocr_unavailable_pages) >= max(1, len(ex.pages) // 2):
                raise PipelineError("ocr_unavailable", "This looks like a scanned document and text recognition (OCR) "
                                    "isn't available on this server yet. Please upload a text-based PDF.")
            material.extracted = {"extraction": ex.to_json()}
            db.commit()
        extraction = material.extracted["extraction"]
        pages = extraction["pages"]
        if sum(len(p["text"].strip()) for p in pages) < 300:
            raise PipelineError("no_text", "We couldn't find enough readable text in this PDF.")

        # C — structuring (cached on the material)
        _stage(db, job, "structuring")
        llm = get_llm()
        if "structure" not in material.extracted:
            structure, sreport = structure_chapter(pages, material.subject, material.chapter)
            material.extracted = {**material.extracted, "structure": structure.model_dump(), "structure_report": sreport}
            db.commit()
        structure = ChapterStructure.model_validate(material.extracted["structure"])

        # D — profile integration (the exact version pinned on the document)
        _stage(db, job, "applying_profile", profile_version=profile.version)
        sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == job.user_id))
        plan = build_plan(profile.dimension_scores, profile.primary_focus, profile.secondary_focus,
                          material.exam_target, sp.preferences if sp else {})
        doc.teaching_plan = plan
        db.commit()

        # E — personalised explanations
        _stage(db, job, "generating_explanations")
        content = generate_teaching_content(structure, plan, material.subject, material.chapter, material.exam_target)

        # E — practice questions (validated inside)
        _stage(db, job, "creating_questions")
        accepted, qreport = generate_questions(structure, plan, material.subject, material.chapter)

        # F — validation
        _stage(db, job, "validating")
        source_pages = {p["page"] for p in pages}
        content, creport = validate_teaching_content(content, structure, source_pages)
        if len(accepted) < 4:
            raise PipelineError("too_few_valid_questions", "Not enough practice questions passed our correctness checks. Please retry.")
        questions: list[dict[str, Any]] = []
        for a in accepted:
            m = a["model"]
            qd = m.model_dump()
            qd.update(validation_status=a["status"], validation_notes=a["notes"], type_label=TYPE_LABELS[m.question_type])
            qd["answer_text"] = _answer_text(qd)
            questions.append(qd)
            db.add(GeneratedQuestion(
                document_id=doc.id, user_id=job.user_id, question_type=m.question_type, exam_category=m.exam_category,
                difficulty=m.difficulty, concept_tested=m.concept_tested[:200],
                question_content={"question": m.question, "options": [o.model_dump() for o in m.options],
                                  "answer_unit": m.answer_unit, "subject": material.subject, "chapter": material.chapter},
                answer={"correct_options": m.correct_options, "numeric_answer": m.numeric_answer, "answer_unit": m.answer_unit},
                solution="\n".join(m.solution_steps), validation_status=a["status"], validation_notes=a["notes"]))
        verified = len(accepted)
        doc.validation_report = {"content": creport, "questions": qreport,
                                 "structure": material.extracted.get("structure_report", {})}
        doc.validation_status = "passed" if creport["passed"] and not qreport["shortfall"] else "passed_with_warnings"
        db.commit()

        # G — rendering
        _stage(db, job, "rendering")
        figures = []
        for f in extraction.get("figures", [])[:8]:
            try:
                figures.append({"page": f["page"], "data_uri": figure_data_uri(storage.get(f["key"]))})
            except Exception:
                continue
        ctx = build_context(title=doc.title, subject=material.subject, chapter=material.chapter, exam_target=material.exam_target,
                            profile_version=profile.version, plan=plan, structure=structure.model_dump(),
                            content=content.model_dump(), questions=questions, figures=figures,
                            original_filename=material.display_filename,
                            validation_summary={"questions_verified": verified,
                                                "questions_total": verified + len(qreport["failed"])})
        pdf = render_pdf(render_html(ctx))
        key = new_key(job.user_id, "generated")
        storage.put(key, pdf)

        # H — delivery
        doc.output_file_path = key
        doc.content = {"plan": plan, "teaching": content.model_dump(), "questions": len(questions)}
        doc.generation_status = "ready"
        job.status = "succeeded"
        _stage(db, job, "ready")
        audit(db, job.user_id, "document.generated", "generated_document", doc.id)
        db.commit()
    except Exception as exc:  # noqa: BLE001 — every failure must be recorded and surfaced safely
        db.rollback()
        if isinstance(exc, PipelineError):
            code, msg = exc.code, exc.user_message
        elif isinstance(exc, LLMNotConfigured):
            code, msg = "llm_not_configured", "AI generation isn't configured on this server yet."
        elif isinstance(exc, LLMError):
            code, msg = "llm_error", "The AI service had a problem. Please retry in a few minutes."
        elif isinstance(exc, IsolatedParseError):
            code, msg = "parse_failed", "We couldn't process this PDF safely."
        else:
            code, msg = "internal_error", "Something went wrong while generating your document. Please retry."
        log.exception("pipeline.failed", extra={"job_id": str(job_id), "stage": job.stage, "code": code})
        job = db.get(ProcessingJob, job_id)
        doc = db.get(GeneratedDocument, job.document_id)
        job.status = "failed"
        job.error_metadata = {"stage": job.stage, "code": code, "message": msg}  # no document content, no stack trace
        if doc:
            doc.generation_status = "failed"
        db.commit()
    finally:
        if llm is not None:
            job = db.get(ProcessingJob, job_id)
            job.llm_input_tokens += llm.usage.input_tokens
            job.llm_output_tokens += llm.usage.output_tokens
        job.duration_seconds = round(time.monotonic() - start, 2)
        db.commit()
        db.close()
