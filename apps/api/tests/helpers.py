"""Small flows shared across test modules -- register+login, and the
full upload->PUT->analyze pipeline against a real fixture from
``packages/engine/tests/fixtures`` (never a hand-authored one, per
``CLAUDE.md``'s fixture convention).
"""

from __future__ import annotations

from pathlib import Path

import httpx

FIXTURES_DIR = Path(__file__).resolve().parents[3] / "packages" / "engine" / "tests" / "fixtures"
EXPECTED_DIR = Path(__file__).resolve().parents[3] / "packages" / "engine" / "tests" / "expected"

DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def register_and_login(client, email: str = "user@example.com", password: str = "password123"):
    r = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def create_project(client, title: str = "My Paper", template_id: str = "ieee-conference") -> dict:
    r = client.post("/api/v1/projects", json={"title": title, "template_id": template_id})
    assert r.status_code == 201, r.text
    return r.json()


def upload_version(client, project_id: str, fixture_name: str) -> dict:
    """Registers a version and PUTs the fixture bytes to the presigned URL.
    Returns the ``POST /projects/{id}/versions`` response body."""

    r = client.post(
        f"/api/v1/projects/{project_id}/versions",
        json={"filename": fixture_name, "content_type": DOCX_CONTENT_TYPE},
    )
    assert r.status_code == 201, r.text
    version = r.json()

    data = (FIXTURES_DIR / fixture_name).read_bytes()
    put_resp = httpx.put(
        version["upload_url"], content=data, headers={"Content-Type": DOCX_CONTENT_TYPE}
    )
    assert put_resp.status_code in (200, 204), put_resp.text
    return version


def analyze_version(client, version_id: str) -> dict:
    r = client.post(f"/api/v1/versions/{version_id}/analyze")
    assert r.status_code == 202, r.text
    return r.json()


def upload_and_analyze(client, project_id: str, fixture_name: str) -> dict:
    """Uploads + analyzes in one call; returns the ``GET /reports/{id}``
    response body once the (synchronous) analysis has completed."""

    version = upload_version(client, project_id, fixture_name)
    accepted = analyze_version(client, version["version_id"])
    r = client.get(f"/api/v1/reports/{accepted['report_id']}")
    assert r.status_code == 200, r.text
    return r.json()
