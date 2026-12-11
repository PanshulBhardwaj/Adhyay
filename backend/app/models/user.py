from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import CreatedAtMixin, IdMixin, JSONType, utcnow


class User(Base, CreatedAtMixin):
    """Mirror of the Supabase auth user. `id` equals the Supabase auth uid (JWT `sub`)."""

    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    account_status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    # Age assurance: "unknown" until declared at the consent gate. No DOB is ever stored.
    age_band: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)
    processing_allowed: Mapped[bool] = mapped_column(default=False, nullable=False)

    __table_args__ = (
        CheckConstraint("account_status in ('active','suspended','deleted')", name="ck_users_status"),
        CheckConstraint("age_band in ('unknown','under_18','adult')", name="ck_users_age_band"),
    )


class UserRole(Base, IdMixin, CreatedAtMixin):
    """Roles live in their own table and are only writable by admins / migrations.
    There is no API path that lets a user set their own role."""

    __tablename__ = "user_roles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    granted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_user_role"),
        CheckConstraint("role in ('admin','content_reviewer')", name="ck_role_values"),
    )


class StudentProfile(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "student_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    exam_target: Mapped[str] = mapped_column(String(16), nullable=False)
    academic_level: Mapped[str] = mapped_column(String(32), nullable=False)
    preparation_stage: Mapped[str] = mapped_column(String(32), nullable=False)
    preferences: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (
        CheckConstraint("exam_target in ('main','advanced','both')", name="ck_sp_exam_target"),
    )
