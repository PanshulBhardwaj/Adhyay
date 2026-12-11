"""Celery worker. Run: celery -A app.modules.jobs.worker worker -Q documents --concurrency=2

Retries: transient failures are retried by the user (POST /jobs/{id}/retry) rather than automatically,
so a broken document doesn't burn LLM budget in a loop. Tasks that crash the worker are redelivered
(acks_late) at most `max_retries` times, after which they land in the `documents.dead` queue."""
from __future__ import annotations

import uuid

from celery import Celery

from app.core.config import get_settings

s = get_settings()
celery_app = Celery("adhyay", broker=s.redis_url, backend=None)
celery_app.conf.update(
    task_acks_late=True, task_reject_on_worker_lost=True, worker_prefetch_multiplier=1,
    task_default_queue="documents", task_time_limit=30 * 60, task_soft_time_limit=28 * 60,
    task_always_eager=s.celery_task_always_eager, broker_connection_retry_on_startup=True,
)


@celery_app.task(name="documents.generate", bind=True, max_retries=2)
def generate_document_task(self, job_id: str) -> None:
    from app.modules.jobs.pipeline import run_generation

    run_generation(uuid.UUID(job_id))


def enqueue_generation(job_id: uuid.UUID) -> None:
    if s.celery_task_always_eager:
        from app.modules.jobs.pipeline import run_generation

        run_generation(job_id)
        return
    generate_document_task.apply_async(args=[str(job_id)])
