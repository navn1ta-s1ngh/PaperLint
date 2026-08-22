"""Users cannot read another user's projects, versions, or reports
(``docs/API_CONTRACT.md``: ``NOT_FOUND``, never ``FORBIDDEN``, so a
stranger's resource is indistinguishable from one that doesn't exist)."""

from __future__ import annotations

from helpers import create_project, register_and_login, upload_and_analyze, upload_version


def test_stranger_cannot_analyze_someone_elses_version(client):
    register_and_login(client, email="owner2@example.com")
    project = create_project(client)
    version = upload_version(client, project["id"], "ieee-invalid.docx")

    register_and_login(client, email="stranger2@example.com")
    r = client.post(f"/api/v1/versions/{version['version_id']}/analyze")
    assert r.status_code == 404


def test_stranger_cannot_read_someone_elses_report(client):
    register_and_login(client, email="owner3@example.com")
    project = create_project(client)
    report = upload_and_analyze(client, project["id"], "ieee-invalid.docx")

    register_and_login(client, email="stranger3@example.com")
    r = client.get(f"/api/v1/reports/{report['report_id']}")
    assert r.status_code == 404


def test_stranger_cannot_compare_someone_elses_versions(client):
    register_and_login(client, email="owner4@example.com")
    project = create_project(client)
    report_a = upload_and_analyze(client, project["id"], "ieee-invalid.docx")
    report_b = upload_and_analyze(client, project["id"], "ieee-valid.docx")

    register_and_login(client, email="stranger4@example.com")
    r = client.get(
        f"/api/v1/projects/{project['id']}/compare",
        params={"from": report_a["version_id"], "to": report_b["version_id"]},
    )
    assert r.status_code == 404


def test_stranger_cannot_upload_a_version_to_someone_elses_project(client):
    register_and_login(client, email="owner5@example.com")
    project = create_project(client)

    register_and_login(client, email="stranger5@example.com")
    r = client.post(
        f"/api/v1/projects/{project['id']}/versions",
        json={
            "filename": "x.docx",
            "content_type": (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ),
        },
    )
    assert r.status_code == 404
