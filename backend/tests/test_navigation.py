"""Verify the complete deterministic navigation-session lifecycle.

The module deliberately sends requests through FastAPI's TestClient rather than
calling services directly. It therefore validates routing, Pydantic serialization,
in-memory persistence across requests, domain errors, and decision endpoints.
"""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _start_session() -> dict[str, object]:
    """Create a fresh session so each test owns independent mutable state."""
    response = client.post(
        "/api/navigation/start",
        json={"journeyId": "journey-phase-1", "routeId": "calmest"},
    )
    assert response.status_code == 200
    return response.json()["data"]


def test_navigation_session_endpoints_match_contract_shape() -> None:
    """Starting, reading, progressing, and comparing routes must share one session."""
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
        "status",
        "updatedAt",
    }

    read_response = client.get(f"/api/navigation/{session_id}")
    assert read_response.status_code == 200
    assert read_response.json()["data"]["id"] == session_id

    # A location sample advances the deterministic integration simulation and proves
    # that validated JSON reaches the stateful service layer.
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
    assert location_response.json()["data"]["currentStepIndex"] == 1
    assert location_response.json()["data"]["remainingDistanceMetres"] < session["remainingDistanceMetres"]

    alternative_response = client.get(f"/api/navigation/{session_id}/alternative-route")
    assert alternative_response.status_code == 200
    assert set(alternative_response.json()["data"]) == {
        "current",
        "alternative",
        "lowestExposure",
        "reason",
    }


def test_navigation_decisions_and_expired_session_error() -> None:
    """Route decisions must persist valid state and reject invalid identifiers."""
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

    ended_session = client.get(f"/api/navigation/{session_id}")
    assert ended_session.json()["data"]["status"] == "ended"

    invalid_route = client.post(
        f"/api/navigation/{session_id}/accept-alternative",
        json={"routeId": "not-a-route"},
    )
    assert invalid_route.status_code == 404
    assert invalid_route.json()["error"]["code"] == "NO_ROUTE_FOUND"

    expired = client.get("/api/navigation/not-a-session")
    assert expired.status_code == 404
    assert expired.json()["error"]["code"] == "NAVIGATION_SESSION_EXPIRED"
