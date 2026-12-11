from __future__ import annotations

import math
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import CurrentUser, get_owned, require_processing_allowed
from app.models import GeneratedDocument, GeneratedQuestion, PracticeAttempt
from app.modules.validation.math_validator import close

router = APIRouter(prefix="/practice", tags=["practice"])


class AnswerIn(BaseModel):
    selected: list[Literal["A", "B", "C", "D"]] | None = Field(default=None, max_length=4)
    value: float | None = Field(default=None, ge=-1e12, le=1e12)
    time_taken_ms: int = Field(ge=0, le=3_600_000)


def _public(q: GeneratedQuestion, attempts: list[PracticeAttempt]) -> dict:
    return {"id": str(q.id), "document_id": str(q.document_id), "question_type": q.question_type,
            "exam_category": q.exam_category, "difficulty": q.difficulty, "concept_tested": q.concept_tested,
            "question": q.question_content["question"], "options": q.question_content.get("options", []),
            "answer_unit": q.question_content.get("answer_unit", ""), "chapter": q.question_content.get("chapter"),
            "subject": q.question_content.get("subject"), "attempted": bool(attempts),
            "last_correct": attempts[-1].is_correct if attempts else None}


@router.get("/questions")
def list_questions(document_id: uuid.UUID | None = Query(default=None),
                   current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    stmt = (select(GeneratedQuestion).join(GeneratedDocument, GeneratedDocument.id == GeneratedQuestion.document_id)
            .where(GeneratedQuestion.user_id == current.id, GeneratedDocument.deleted_at.is_(None)))
    if document_id:
        get_owned(db, GeneratedDocument, document_id, current.id)
        stmt = stmt.where(GeneratedQuestion.document_id == document_id)
    qs = db.scalars(stmt.order_by(GeneratedQuestion.created_at.desc()).limit(200)).all()
    atts: dict[uuid.UUID, list[PracticeAttempt]] = {}
    for a in db.scalars(select(PracticeAttempt).where(PracticeAttempt.user_id == current.id).order_by(PracticeAttempt.created_at)):
        atts.setdefault(a.question_id, []).append(a)
    return [_public(q, atts.get(q.id, [])) for q in qs]


@router.post("/questions/{question_id}/answer")
def answer(question_id: uuid.UUID, body: AnswerIn, current: CurrentUser = Depends(require_processing_allowed), db: Session = Depends(get_db)):
    q = get_owned(db, GeneratedQuestion, question_id, current.id)
    key = q.answer
    if key.get("correct_options"):
        if not body.selected:
            raise HTTPException(422, "Select at least one option")
        correct = sorted(set(body.selected)) == sorted(key["correct_options"])
    else:
        if body.value is None or not math.isfinite(body.value):
            raise HTTPException(422, "Enter a number")
        correct = close(body.value, float(key["numeric_answer"]), rel=1e-2, abs_tol=1e-2)
    db.add(PracticeAttempt(user_id=current.id, question_id=q.id, is_correct=correct, time_taken_ms=body.time_taken_ms))
    db.commit()
    return {"correct": correct, "answer": key, "solution": q.solution, "validation_status": q.validation_status}
