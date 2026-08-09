"""Verify the lightweight health endpoint and canonical success envelope.

This test is intentionally independent of feature services. A failure here usually
indicates application composition, router registration, or serialization problems.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_uses_success_envelope() -> None:
    """Health must be reachable and use the same data envelope as feature APIs."""
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}
