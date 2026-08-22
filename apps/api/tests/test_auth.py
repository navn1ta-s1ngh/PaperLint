"""Register, login, refresh, rotation, reuse detection, logout; protected
routes rejecting missing/expired access tokens (spec §11,
``docs/API_CONTRACT.md``)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from helpers import register_and_login
from jose import jwt


def test_register_returns_user_and_never_leaks_password_hash(client):
    r = client.post(
        "/api/v1/auth/register", json={"email": "new@example.com", "password": "password123"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new@example.com"
    assert "id" in body and "created_at" in body
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_email_is_conflict(client):
    client.post("/api/v1/auth/register", json={"email": "dup@example.com", "password": "abcdefgh"})
    r = client.post(
        "/api/v1/auth/register", json={"email": "dup@example.com", "password": "zzzzzzzz"}
    )
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "CONFLICT"


def test_register_weak_password_is_validation_error(client):
    r = client.post(
        "/api/v1/auth/register", json={"email": "weak@example.com", "password": "short"}
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_sets_cookies_and_returns_user(client):
    body = register_and_login(client, email="login@example.com")
    assert body["email"] == "login@example.com"
    settings = get_settings()
    assert settings.access_cookie_name in client.cookies
    assert settings.refresh_cookie_name in client.cookies


def test_login_wrong_password_same_error_as_unknown_email(client):
    email = "known@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})

    r1 = client.post("/api/v1/auth/login", json={"email": email, "password": "wrongpass"})
    r2 = client.post(
        "/api/v1/auth/login", json={"email": "unknown@example.com", "password": "wrongpass"}
    )

    assert r1.status_code == r2.status_code == 400
    assert r1.json() == r2.json()


def test_protected_route_rejects_missing_token(client):
    r = client.get("/api/v1/projects")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHENTICATED"


def test_protected_route_rejects_expired_token(client):
    body = register_and_login(client, email="expired@example.com")

    settings = get_settings()
    expired_payload = {
        "sub": body["id"],
        "type": "access",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    expired_token = jwt.encode(expired_payload, settings.jwt_secret, algorithm="HS256")
    client.cookies.set(settings.access_cookie_name, expired_token)

    r = client.get("/api/v1/projects")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHENTICATED"


def test_protected_route_accepts_valid_session(client):
    register_and_login(client, email="valid@example.com")

    r = client.get("/api/v1/projects")
    assert r.status_code == 200
    assert r.json() == {"projects": []}


def test_refresh_rotates_tokens_and_new_session_still_works(client):
    register_and_login(client, email="rotate@example.com")

    settings = get_settings()
    old_refresh = client.cookies.get(settings.refresh_cookie_name)

    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 200
    new_refresh = client.cookies.get(settings.refresh_cookie_name)
    assert new_refresh != old_refresh

    r = client.get("/api/v1/projects")
    assert r.status_code == 200


def test_refresh_reuse_is_detected_and_revokes_the_family(client):
    register_and_login(client, email="reuse@example.com")

    settings = get_settings()
    first_refresh = client.cookies.get(settings.refresh_cookie_name)

    # Rotate once -- this is now a "used" (revoked) token.
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 200
    second_refresh = client.cookies.get(settings.refresh_cookie_name)
    assert second_refresh != first_refresh

    # Replay the already-rotated first refresh token.
    client.cookies.set(settings.refresh_cookie_name, first_refresh)
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "REFRESH_REUSE_DETECTED"

    # The whole family is now dead -- even the second (legitimately
    # rotated) token no longer works.
    client.cookies.set(settings.refresh_cookie_name, second_refresh)
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401


def test_logout_clears_cookies_and_revokes_refresh_token(client):
    register_and_login(client, email="logout@example.com")

    settings = get_settings()
    refresh_token = client.cookies.get(settings.refresh_cookie_name)

    r = client.post("/api/v1/auth/logout")
    assert r.status_code == 204

    # The revoked refresh token can no longer be used to get a new session.
    client.cookies.set(settings.refresh_cookie_name, refresh_token)
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401
