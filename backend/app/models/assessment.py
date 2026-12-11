from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import CreatedAtMixin, IdMixin, JSONType, utcnow


class DiagnosticQuestion(Base, CreatedAtMixin):
    """Seeded from the versioned question bank in app/modules/diagnostic/question_bank.py."""

    __tablename__ = "diagnostic_questions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    bank_version: Mapped[str] = mapped_column(String(16), nullable=False)
    dimension: Mapped[str] = mapped_column(String(4), nullable=False)  # primary dimension
    question_type: Mapped[str] = mapped_column(String(24), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    question_content: Mapped[dict] = mapped_column(JSONType, nullable=False)
    answer_data: Mapped[dict] = mapped_column(JSONType, nullable=False)  # never sent to the client
    scoring_metadata: Mapped[dict] = mapped_column(JSONType, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AssessmentAttempt(Base, IdMixin):
    __tablename__ = "assessment_attempts"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    bank_version: Mapped[str] = mapped_column(String(16), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="in_progress", nullable=False)
    __table_args__ = (
        CheckConstraint("status in ('in_progress','completed','abandoned')", name="ck_attempt_status"),
    )


class AssessmentResponse(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "assessment_responses"
    attempt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("diagnostic_questions.id"), nullable=False)
    answer: Mapped[dict] = mapped_column(JSONType, nullable=False)
    correctness: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0..1, null for study cards
    confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_taken_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    error_category: Mapped[str | None] = mapped_column(String(24), nullable=True)
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_response_per_question"),
        CheckConstraint("confidence is null or (confidence between 1 and 5)", name="ck_confidence"),
        CheckConstraint("time_taken_ms >= 0 and time_taken_ms <= 3600000", name="ck_time"),
        CheckConstraint("attempts >= 1 and attempts <= 50", name="ck_attempts"),
    )
