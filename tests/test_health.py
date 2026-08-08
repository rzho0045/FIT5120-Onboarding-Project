"""Contract tests for the health endpoint and success envelope."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_uses_success_envelope() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"
    assert response.json()["data"]["environment"] == "development"
