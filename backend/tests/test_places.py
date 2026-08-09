"""Verify place response fields, deterministic filtering, and validation errors.

These tests protect the frontend autocomplete contract while the backend still uses
fixtures. A future provider implementation must continue satisfying the same cases.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_place_search_matches_contract_fields() -> None:
    """Every suggestion must expose the exact fields consumed by the frontend."""
    response = client.get("/api/places/search", params={"query": "Flinders"})

    assert response.status_code == 200
    place = response.json()["data"][0]
    assert set(place) == {
        "id",
        "name",
        "address",
        "latitude",
        "longitude",
        "withinSupportedArea",
    }
    assert place["withinSupportedArea"] is True


def test_place_search_filters_distinct_locations() -> None:
    """Queries must produce meaningful distinct results and an honest empty state."""
    library = client.get("/api/places/search", params={"query": "state library"})
    assert library.status_code == 200
    assert [place["id"] for place in library.json()["data"]] == ["library"]

    missing = client.get("/api/places/search", params={"query": "not a cbd place"})
    assert missing.status_code == 200
    assert missing.json()["data"] == []


def test_reverse_geocode_returns_place_envelope() -> None:
    """Valid coordinates must survive reverse-geocoding serialization unchanged."""
    response = client.get(
        "/api/places/reverse-geocode", params={"lat": -37.8183, "lng": 144.9671}
    )

    assert response.status_code == 200
    assert response.json()["data"]["latitude"] == -37.8183
    assert response.json()["data"]["longitude"] == 144.9671


def test_validation_errors_use_contract_error_envelope() -> None:
    """FastAPI validation failures must use the shared machine-readable envelope."""
    response = client.get("/api/places/search", params={"query": ""})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Request validation failed."
    assert error["details"]
