"""``GET /projects/{id}/compare`` -- resolved/new/persisting, keyed on
``(rule_id, section_path)``, never ``block_id`` (``docs/API_CONTRACT.md``).
"""

from __future__ import annotations

from helpers import create_project, register_and_login, upload_and_analyze


def test_compare_invalid_to_valid_is_all_resolved(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")

    invalid_report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")
    valid_report = upload_and_analyze(client, project["id"], "ieee-valid.docx")

    r = client.get(
        f"/api/v1/projects/{project['id']}/compare",
        params={"from": invalid_report["version_id"], "to": valid_report["version_id"]},
    )
    assert r.status_code == 200
    body = r.json()

    assert body["from"]["version_id"] == invalid_report["version_id"]
    assert body["to"]["version_id"] == valid_report["version_id"]
    assert len(body["resolved"]) == invalid_report["result"]["summary"]["total"] > 0
    assert body["new"] == []
    assert body["persisting"] == []

    # Every resolved issue is the engine's own Issue shape.
    sample = body["resolved"][0]
    expected_keys = {"rule_id", "severity", "engine_source", "location", "message", "source"}
    assert expected_keys <= sample.keys()


def test_compare_valid_to_invalid_is_all_new(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")

    valid_report = upload_and_analyze(client, project["id"], "ieee-valid.docx")
    invalid_report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    r = client.get(
        f"/api/v1/projects/{project['id']}/compare",
        params={"from": valid_report["version_id"], "to": invalid_report["version_id"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["resolved"] == []
    assert len(body["new"]) == invalid_report["result"]["summary"]["total"] > 0
    assert body["persisting"] == []


def test_compare_identical_reupload_is_all_persisting(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")

    report_a = upload_and_analyze(client, project["id"], "ieee-invalid.docx")
    report_b = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    r = client.get(
        f"/api/v1/projects/{project['id']}/compare",
        params={"from": report_a["version_id"], "to": report_b["version_id"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["resolved"] == []
    assert body["new"] == []
    assert len(body["persisting"]) == report_a["result"]["summary"]["total"] > 0


def test_compare_requires_completed_reports(client):
    register_and_login(client)
    project = create_project(client, template_id="ieee-conference")

    # Register a version but never analyze it.
    r = client.post(
        f"/api/v1/projects/{project['id']}/versions",
        json={
            "filename": "ieee-invalid.docx",
            "content_type": (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ),
        },
    )
    unanalyzed_version_id = r.json()["version_id"]

    invalid_report = upload_and_analyze(client, project["id"], "ieee-valid.docx")

    r = client.get(
        f"/api/v1/projects/{project['id']}/compare",
        params={"from": unanalyzed_version_id, "to": invalid_report["version_id"]},
    )
    assert r.status_code == 404
