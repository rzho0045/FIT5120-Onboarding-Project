"""Contract tests for the health endpoint and success envelope."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_uses_success_envelope() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}


def test_database_health_check_reports_connected(monkeypatch) -> None:
    monkeypatch.setattr("app.api.health.check_database", lambda: None)

    response = client.get("/api/health/database")

    assert response.status_code == 200
    assert response.json() == {
        "data": {"status": "ok", "database": "connected"}
    }
