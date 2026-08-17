"""The processing pipeline (spec §12): Upload -> Report creation -> Celery
task -> Engine -> Persist issues -> Report completion.

Not implemented yet -- Phase 5 (spec §15). The task signature and the
shape of its steps are fixed now so the API's job-dispatch code can be
written against a stable task name and argument list before the body
exists. This task must never reimplement or override an engine decision
(spec §6.3) -- its job is orchestration only: fetch, call
``lint_document``, write rows.
"""

from __future__ import annotations

from worker.celery_app import celery_app


@celery_app.task(name="worker.tasks.process_version")
def process_version(version_id: str) -> None:
    """Intended steps, once implemented:

    1. Load the ``Version`` row and mark its ``Report`` as running.
    2. Download the file from storage via ``worker.storage``.
    3. Load the project's rule spec and call
       ``paperlint_engine.lint_document(file_path, rule_spec)``.
    4. Persist the returned issues against the report.
    5. Mark the report completed (or failed, on exception).
    """

    raise NotImplementedError("version processing is Phase 5 work — see spec §15")
