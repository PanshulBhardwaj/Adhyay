from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog

log = logging.getLogger("adhyay.audit")

# Keys that must never land in audit metadata.
_FORBIDDEN_KEYS = {"password", "otp", "token", "api_key", "secret", "document_text", "answer_text"}


def audit(db: Session, actor_id: uuid.UUID | None, action: str, resource_type: str,
          resource_id: str | uuid.UUID | None = None, **metadata: Any) -> None:
    clean = {k: v for k, v in metadata.items() if k.lower() not in _FORBIDDEN_KEYS}
    db.add(AuditLog(actor_id=actor_id, action=action, resource_type=resource_type,
                    resource_id=str(resource_id) if resource_id else None, metadata_=clean))
    log.info("audit", extra={"action": action, "resource_type": resource_type, "resource_id": str(resource_id)})
