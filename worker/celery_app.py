"""Celery application instance.

The worker is deliberately thin (spec §12): fetch the file from object
storage, call ``paperlint_engine.lint_document``, persist the result. It
imports the engine, never the API app -- it must not depend on
``apps/api``'s auth or persistence internals (spec §6.3), only on the
same database it writes reports/issues to and the same storage bucket
it reads uploads from.
"""

from __future__ import annotations

import os

from celery import Celery

celery_app = Celery(
    "paperlint_worker",
    broker=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
    include=["worker.tasks.lint_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
