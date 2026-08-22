"""Project CRUD, template_id validation against the engine's bundled
specs, and cross-user isolation (``docs/API_CONTRACT.md``)."""

from __future__ import annotations

from helpers import create_project, register_and_login


def test_create_and_list_project(client):
    register_and_login(client)
    project = create_project(client, title="Paper A", template_id="ieee-conference")
    assert project["title"] == "Paper A"
    assert project["template_id"] == "ieee-conference"

    r = client.get("/api/v1/projects")
    assert r.status_code == 200
    titles = [p["title"] for p in r.json()["projects"]]
    assert titles == ["Paper A"]


def test_create_project_rejects_unknown_template(client):
    register_and_login(client)
    r = client.post("/api/v1/projects", json={"title": "Bad", "template_id": "not-a-real-template"})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_project_accepts_template_alias(client):
    register_and_login(client)
    # `docs/API_CONTRACT.md`: template_id "must resolve against the
    # engine's bundled templates (canonical id or alias)".
    r = client.post("/api/v1/projects", json={"title": "Alias Test", "template_id": "elsevier"})
    assert r.status_code == 201


def test_get_project_includes_versions(client):
    register_and_login(client)
    project = create_project(client)

    r = client.get(f"/api/v1/projects/{project['id']}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == project["id"]
    assert body["versions"] == []


def test_get_unknown_project_is_not_found(client):
    register_and_login(client)
    r = client.get("/api/v1/projects/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_user_cannot_see_another_users_project(client):
    register_and_login(client, email="owner@example.com")
    project = create_project(client)

    # A different session -- register/login as someone else.
    register_and_login(client, email="stranger@example.com")
    r = client.get(f"/api/v1/projects/{project['id']}")
    assert r.status_code == 404  # never FORBIDDEN -- see docs/API_CONTRACT.md

    r = client.get("/api/v1/projects")
    assert r.json() == {"projects": []}
