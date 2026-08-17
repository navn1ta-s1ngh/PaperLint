"""Confirms the FastAPI app assembles and /health responds -- the one
end-to-end check this scaffold phase asks for (see repo root instructions,
"VALIDATION" step 4)."""

from __future__ import annotations

from app.main import app
from fastapi.testclient import TestClient


def test_health_returns_ok():
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
