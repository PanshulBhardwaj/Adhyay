"""Retention job: delete generated documents and originals older than DOCUMENT_RETENTION_DAYS, and expired
guardian-consent requests. Schedule daily (cron / Celery beat). See docs/compliance.md#retention."""
from datetime import timedelta

from sqlalchemy import delete, select

from app.core.audit import audit
from app.core.config import get_settings
from app.core.db import session_factory
from app.models import GeneratedDocument, GuardianConsentRequest, StudyMaterial
from app.models.base import utcnow
from app.storage.backend import get_storage

if __name__ == "__main__":
    cutoff = utcnow() - timedelta(days=get_settings().document_retention_days)
    storage = get_storage()
    with session_factory()() as db:
        n = 0
        for d in db.scalars(select(GeneratedDocument).where(GeneratedDocument.created_at < cutoff, GeneratedDocument.deleted_at.is_(None))):
            if d.output_file_path:
                storage.delete(d.output_file_path)
            d.output_file_path, d.content, d.deleted_at = None, None, utcnow()
            n += 1
        for m in db.scalars(select(StudyMaterial).where(StudyMaterial.created_at < cutoff, StudyMaterial.deleted_at.is_(None))):
            storage.delete(m.original_file_path)
            m.extracted, m.deleted_at = None, utcnow()
            n += 1
        db.execute(delete(GuardianConsentRequest).where(GuardianConsentRequest.expires_at < utcnow() - timedelta(days=30)))
        audit(db, None, "retention.purge", "system", None, items=n)
        db.commit()
        print(f"Purged {n} items")
