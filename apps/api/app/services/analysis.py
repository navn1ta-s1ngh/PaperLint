"""The one function ``POST /versions/{id}/analyze`` calls into.

Kept isolated on purpose (brief's own instruction): downloads the
uploaded file from storage, calls the engine's ``lint_document``, and
persists a ``Report`` + its ``Issue``/``ReportSkip``/``ReportRuleError``
rows -- synchronously, in this same call, for Phase 3. Phase 4 turns this
into a Celery task; because every side effect (storage I/O, engine call,
persistence) already lives in this one function, that move only ever has
to relocate *this* call onto a queue, not rewrite the router, the error
mapping, or the persistence shape around it.

Engine exceptions are mapped to the HTTP error table in
``docs/API_CONTRACT.md`` here, not in the router: ``InputError`` ->
``VALIDATION_ERROR`` (400), ``SpecError`` -> ``SPEC_ERROR`` (500). A rule
execution failure (``LintResult.rule_errors`` non-empty) is *not* an
error at all -- the request still succeeds; the report is persisted with
``status: completed`` (job-level) and the engine's own
``status: completed_with_errors`` inside ``result`` (spec §6.3's
three-way taxonomy, unchanged from the engine).
"""

from __future__ import annotations

import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from paperlint_engine import ENGINE_VERSION, InputError
from paperlint_engine import SpecError as EngineSpecError
from paperlint_engine.api import lint_document
from paperlint_engine.model.serialize import to_dict

from app.core.config import get_settings
from app.core.errors import payload_too_large, spec_error, validation_error
from app.models.issue import Issue as IssueRow
from app.models.issue import IssueEngineSource, IssueSeverity
from app.models.report import Report, ReportStatus
from app.models.report_rule_error import ReportRuleError
from app.models.report_skip import ReportSkip
from app.models.version import Version
from app.services.storage import StorageClient
from app.services.templates import resolve_template_spec


def analyze_version(db, storage: StorageClient, version: Version) -> Report:  # noqa: ANN001
    settings = get_settings()
    project = version.project

    try:
        spec = resolve_template_spec(project.template_id)
    except EngineSpecError as exc:
        raise spec_error(str(exc)) from exc
    if spec is None:
        raise spec_error(
            f"template {project.template_id!r} is no longer resolvable against the bundled specs"
        )

    report = Report(
        id=uuid.uuid4(),
        version_id=version.id,
        status=ReportStatus.RUNNING,
        engine_version=ENGINE_VERSION,
        spec_version=spec.spec_version,
        started_at=datetime.now(timezone.utc),
    )
    db.add(report)
    db.commit()

    try:
        raw_bytes = storage.download_bytes(version.storage_key)
    except Exception as exc:  # noqa: BLE001 -- any storage failure maps the same way
        report.status = ReportStatus.FAILED
        report.completed_at = datetime.now(timezone.utc)
        report.error_message = f"could not download uploaded file: {exc}"
        db.commit()
        raise validation_error("uploaded file could not be retrieved from storage") from exc

    if len(raw_bytes) > settings.max_upload_size_bytes:
        report.status = ReportStatus.FAILED
        report.completed_at = datetime.now(timezone.utc)
        report.error_message = "uploaded file exceeds the configured size limit"
        db.commit()
        raise payload_too_large()

    # Written under the *original* uploaded filename (recovered from the
    # storage key's last path segment), not a random tempfile name --
    # otherwise `result.document.filename` would report a meaningless
    # `tmpXXXXXX.docx` instead of what the user actually uploaded.
    original_filename = version.storage_key.rsplit("/", 1)[-1]
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / original_filename
        tmp_path.write_bytes(raw_bytes)
        try:
            result = lint_document(tmp_path, spec)
        except InputError as exc:
            report.status = ReportStatus.FAILED
            report.completed_at = datetime.now(timezone.utc)
            report.error_message = str(exc)
            db.commit()
            raise validation_error(str(exc)) from exc

    now = datetime.now(timezone.utc)
    report.status = ReportStatus.COMPLETED
    report.completed_at = now
    report.engine_version = result.engine_version
    report.spec_version = result.spec_version
    report.result = to_dict(result)

    if version.file_hash is None:
        version.file_hash = result.document.file_hash

    for issue in result.issues:
        db.add(
            IssueRow(
                id=uuid.uuid4(),
                report_id=report.id,
                rule_id=issue.rule_id,
                severity=IssueSeverity(issue.severity.value),
                engine_source=IssueEngineSource(issue.engine_source.value),
                block_id=issue.location.block_id,
                paragraph_index=issue.location.paragraph_index,
                section_path=issue.location.section_path,
                message=issue.message,
                source=issue.source,
                suggestion=issue.suggestion,
                metadata_=issue.metadata,
            )
        )

    for skip in result.skipped_rules:
        db.add(
            ReportSkip(
                id=uuid.uuid4(),
                report_id=report.id,
                rule_id=skip.rule_id,
                reason=skip.reason.value,
            )
        )

    for err in result.rule_errors:
        db.add(
            ReportRuleError(
                id=uuid.uuid4(), report_id=report.id, rule_id=err.rule_id, error=err.error
            )
        )

    db.commit()
    db.refresh(report)
    return report
