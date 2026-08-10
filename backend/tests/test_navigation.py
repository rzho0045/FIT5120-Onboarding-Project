"""Contract tests for navigation-session, location, and decision endpoints."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _start_session() -> dict[str, object]:
    response = client.post(
        "/api/navigation/start",
        json={"journeyId": "journey-phase-1", "routeId": "calmest"},
    )
    assert response.status_code == 200
    return response.json()["data"]


def test_navigation_session_endpoints_match_contract_shape() -> None:
    session = _start_session()
    session_id = str(session["id"])

    assert set(session) == {
        "id",
        "selectedRouteId",
        "instruction",
        "nextInstruction",
        "remainingMinutes",
        "remainingDistanceMetres",
        "sensoryLoad",
        "crowdLevel",
        "currentStreet",
        "currentStepIndex",
        "updatedAt",
    }

    read_response = client.get(f"/api/navigation/{session_id}")
    assert read_response.status_code == 200
    assert read_response.json()["data"]["id"] == session_id

    location_response = client.post(
        f"/api/navigation/{session_id}/location",
        json={
            "latitude": -37.815,
            "longitude": 144.966,
            "accuracyMetres": 12,
            "recordedAt": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert location_response.status_code == 200
    assert set(location_response.json()["data"]) == set(session)
    assert location_response.json()["data"]["sensoryLoad"] == "low"
    assert location_response.json()["data"]["crowdLevel"] == "low"

    alternative_response = client.get(f"/api/navigation/{session_id}/alternative-route")
    assert alternative_response.status_code == 200
    assert set(alternative_response.json()["data"]) == {
        "current",
        "alternative",
        "lowestExposure",
        "reason",
    }

    simulated = client.post(f"/api/navigation/{session_id}/simulate-crowd")
    assert simulated.status_code == 200
    assert simulated.json()["data"]["crowdLevel"] == "high"
    assert simulated.json()["data"]["sensoryLoad"] == "high"


def test_navigation_decisions_and_expired_session_error() -> None:
    session = _start_session()
    session_id = str(session["id"])

    accepted = client.post(
        f"/api/navigation/{session_id}/accept-alternative", json={"routeId": "balanced"}
    )
    assert accepted.status_code == 200
    assert accepted.json()["data"]["selectedRouteId"] == "balanced"

    keep_current = client.post(f"/api/navigation/{session_id}/keep-current")
    assert keep_current.status_code == 204

    ended = client.post(f"/api/navigation/{session_id}/end")
    assert ended.status_code == 200
    assert ended.json()["data"]["status"] == "ended"
    assert client.get(f"/api/navigation/{session_id}").status_code == 404

    invalid_session = _start_session()
    invalid_route = client.post(
        f"/api/navigation/{invalid_session['id']}/accept-alternative",
        json={"routeId": "not-a-route"},
    )
    assert invalid_route.status_code == 404
    assert invalid_route.json()["error"]["code"] == "NO_ROUTE_FOUND"

    expired = client.get("/api/navigation/not-a-session")
    assert expired.status_code == 404
    assert expired.json()["error"]["code"] == "NAVIGATION_SESSION_EXPIRED"
