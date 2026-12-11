from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import CreatedAtMixin, IdMixin, JSONType, utcnow

SUBJECTS = ("physics", "chemistry", "mathematics")
EXAM_TARGETS = ("main", "advanced", "both")


class StudyMaterial(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "study_materials"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(16), nullable=False)
    chapter: Mapped[str] = mapped_column(String(120), nullable=False)
    exam_target: Mapped[str] = mapped_column(String(16), nullable=False)
    display_filename: Mapped[str] = mapped_column(String(200), nullable=False)  # sanitized, for display only
    original_file_path: Mapped[str] = mapped_column(String(300), nullable=False)  # opaque storage key
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False)
    processing_status: Mapped[str] = mapped_column(String(24), default="uploaded", nullable=False)
    extracted: Mapped[dict | None] = mapped_column(JSONType, nullable=True)  # page-level text, structured chapter
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("subject in ('physics','chemistry','mathematics')", name="ck_sm_subject"),
        CheckConstraint("exam_target in ('main','advanced','both')", name="ck_sm_exam"),
        CheckConstraint("size_bytes > 0", name="ck_sm_size"),
        CheckConstraint("page_count > 0", name="ck_sm_pages"),
    )


class GeneratedDocument(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "generated_documents"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    material_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("study_materials.id", ondelete="CASCADE"), index=True)
    learning_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learning_profiles.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    output_file_path: Mapped[str | None] = mapped_column(String(300))
    generation_status: Mapped[str] = mapped_column(String(24), default="queued", nullable=False)
    validation_status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    validation_report: Mapped[dict] = mapped_column(JSONType, default=dict)
    teaching_plan: Mapped[dict] = mapped_column(JSONType, default=dict)
    content: Mapped[dict | None] = mapped_column(JSONType)  # structured content used for rendering
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class GeneratedQuestion(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "generated_questions"
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("generated_documents.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    exam_category: Mapped[str] = mapped_column(String(16), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    concept_tested: Mapped[str] = mapped_column(String(200), nullable=False)
    question_content: Mapped[dict] = mapped_column(JSONType, nullable=False)
    answer: Mapped[dict] = mapped_column(JSONType, nullable=False)
    solution: Mapped[str] = mapped_column(Text, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(24), nullable=False)
    validation_notes: Mapped[list] = mapped_column(JSONType, default=list)


class PracticeAttempt(Base, IdMixin, CreatedAtMixin):
    """Real practice answers — the only source for chapter mastery on the dashboard."""

    __tablename__ = "practice_attempts"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("generated_questions.id", ondelete="CASCADE"))
    is_correct: Mapped[bool] = mapped_column(nullable=False)
    time_taken_ms: Mapped[int] = mapped_column(Integer, nullable=False)


class ProcessingJob(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "processing_jobs"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    material_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("study_materials.id", ondelete="CASCADE"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("generated_documents.id", ondelete="CASCADE"))
    job_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="queued", nullable=False)
    stage: Mapped[str] = mapped_column(String(32), default="upload_received", nullable=False)
    progress_metadata: Mapped[dict] = mapped_column(JSONType, default=dict)
    error_metadata: Mapped[dict | None] = mapped_column(JSONType)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    llm_input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    llm_output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float | None] = mapped_column(Float)
    __table_args__ = (
        CheckConstraint("status in ('queued','running','succeeded','failed')", name="ck_job_status"),
    )
