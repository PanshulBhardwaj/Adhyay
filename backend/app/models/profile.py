from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import CreatedAtMixin, IdMixin, JSONType


class LearningProfile(Base, IdMixin, CreatedAtMixin):
    """Immutable, versioned. A new assessment creates a new version; old ones are kept so
    every generated document can point at the exact profile it used."""

    __tablename__ = "learning_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="SET NULL"))
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    scoring_version: Mapped[str] = mapped_column(String(16), nullable=False)
    dimension_scores: Mapped[dict] = mapped_column(JSONType, nullable=False)
    primary_focus: Mapped[str | None] = mapped_column(String(4))
    secondary_focus: Mapped[str | None] = mapped_column(String(4))
    strengths: Mapped[list] = mapped_column(JSONType, default=list)
    recommendations: Mapped[list] = mapped_column(JSONType, default=list)
    evidence: Mapped[dict] = mapped_column(JSONType, default=dict)
    assessment_confidence: Mapped[str] = mapped_column(String(16), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "version", name="uq_profile_version"),)
