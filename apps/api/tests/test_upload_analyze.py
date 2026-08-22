"""Upload flow end to end, analysis persisting issues with full location
fields, and the ``GET /reports/{id}`` passthrough being byte-identical to
the engine's own golden JSON (``docs/API_CONTRACT.md``'s "LintResult
passthrough" hard rule).
"""

from __future__ import annotations

import json
import uuid

from app.models.issue import Issue
from app.models.report import Report
from conftest import TestingSessionLocal
from helpers import (
    EXPECTED_DIR,
    create_project,
    register_and_login,
    upload_and_analyze,
    upload_version,
)


def test_upload_flow_end_to_end_registers_version_and_uploads_bytes(client):
    register_and_login(client)
    project = create_project(client)

    version = upload_version(client, project["id"], "ieee-invalid.docx")
    assert version["version_no"] == 1
    assert version["upload_method"] == "PUT"
    assert "upload_url" in version and "expires_at" in version


def test_version_numbers_increment_per_project(client):
    register_and_login(client)
    project = create_project(client)

    v1 = upload_version(client, project["id"], "ieee-invalid.docx")
    v2 = upload_version(client, project["id"], "ieee-valid.docx")
    assert v1["version_no"] == 1
    assert v2["version_no"] == 2


def test_create_version_rejects_unsupported_content_type(client):
    register_and_login(client)
    project = create_project(client)
    r = client.post(
        f"/api/v1/projects/{project['id']}/versions",
        json={"filename": "paper.pdf", "content_type": "application/pdf"},
    )
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_analyze_report_matches_engine_golden_json_exactly(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")

    report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    assert report["status"] == "completed"
    expected = json.loads((EXPECTED_DIR / "ieee-invalid.json").read_text())
    assert report["result"] == expected


def test_analyze_persists_issues_with_full_location_fields(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")
    report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    report_id = uuid.UUID(report["report_id"])
    db = TestingSessionLocal()
    try:
        row_count = db.query(Issue).filter(Issue.report_id == report_id).count()
        assert row_count == report["result"]["summary"]["total"] > 0

        rows = db.query(Issue).filter(Issue.report_id == report_id).all()
        for row in rows:
            assert row.block_id  # e.g. "heading-2", never blank
            assert isinstance(row.paragraph_index, int)
            assert row.section_path
            assert row.rule_id and row.message and row.source

        # Cross-check one specific issue against the engine's own golden
        # file so location fields aren't just "present", they're *right*.
        first_expected = json.loads((EXPECTED_DIR / "ieee-invalid.json").read_text())["issues"][0]
        first_row = next(r for r in rows if r.rule_id == first_expected["rule_id"])
        assert first_row.block_id == first_expected["location"]["block_id"]
        assert first_row.paragraph_index == first_expected["location"]["paragraph_index"]
        assert first_row.section_path == first_expected["location"]["section_path"]
    finally:
        db.close()


def test_analyze_completed_with_zero_issues_for_valid_fixture(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")
    report = upload_and_analyze(client, project["id"], "ieee-valid.docx")

    assert report["result"]["status"] == "completed"
    assert report["result"]["summary"]["total"] == 0
    assert report["result"]["issues"] == []


def test_analyze_persists_skipped_rules(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")
    report = upload_and_analyze(client, project["id"], "ieee-valid.docx")

    # IEEE-ABS-002 (the one LLM rule) always skips, reason llm_not_implemented.
    assert report["result"]["skipped_rules"], "expected at least one skipped rule"
    assert any(s["reason"] == "llm_not_implemented" for s in report["result"]["skipped_rules"])


def test_analyze_unknown_version_is_not_found(client):
    register_and_login(client)
    r = client.post("/api/v1/versions/00000000-0000-0000-0000-000000000000/analyze")
    assert r.status_code == 404


def test_report_belongs_to_correct_version(client):
    register_and_login(client)
    project = create_project(client)
    report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    db = TestingSessionLocal()
    try:
        row = db.get(Report, uuid.UUID(report["report_id"]))
        assert str(row.version_id) == report["version_id"]
    finally:
        db.close()
