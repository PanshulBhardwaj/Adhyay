from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import IdMixin, JSONType, utcnow


class ConsentRecord(Base, IdMixin):
    """Append-only. Withdrawal is a new row with status='withdrawn', never an update."""

    __tablename__ = "consent_records"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    consent_type: Mapped[str] = mapped_column(String(40), nullable=False)
    consent_version: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    actor: Mapped[str] = mapped_column(String(16), default="user", nullable=False)  # user | guardian
    metadata_: Mapped[dict] = mapped_column("metadata", JSONType, default=dict)
    __table_args__ = (
        CheckConstraint("status in ('granted','withdrawn','pending')", name="ck_consent_status"),
        CheckConstraint("actor in ('user','guardian')", name="ck_consent_actor"),
    )


class GuardianConsentRequest(Base, IdMixin):
    """Verifiable parental consent request. Only a SHA-256 of the token is stored; the guardian's
    email is stored only so the request can be re-sent and is deleted with the account."""

    __tablename__ = "guardian_consent_requests"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    guardian_email: Mapped[str] = mapped_column(String(320), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision: Mapped[str | None] = mapped_column(String(16))


class AuditLog(Base, IdMixin):
    __tablename__ = "audit_logs"
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONType, default=dict)
