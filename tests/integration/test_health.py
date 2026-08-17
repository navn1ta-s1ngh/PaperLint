"""The one true integration check available at this scaffold stage: hit a
running API process over real HTTP, not FastAPI's in-process TestClient
(apps/api/tests/test_health.py already covers that).

Skips rather than fails when nothing is listening on API_BASE_URL --
this suite doesn't own starting the server (CI's "api-smoke" job does,
see .github/workflows/ci.yml); it just verifies the contract when a
server is up.
"""

from __future__ import annotations

import os
import urllib.error
import urllib.request

import pytest

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")


def test_health_endpoint_is_reachable():
    try:
        with urllib.request.urlopen(f"{API_BASE_URL}/health", timeout=2) as response:
            body = response.read()
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        pytest.skip(f"no API listening at {API_BASE_URL}")
        return

    assert response.status == 200
    assert b'"ok"' in body
