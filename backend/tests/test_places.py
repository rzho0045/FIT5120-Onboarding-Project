"""Contract tests for place search, reverse geocoding, and validation errors."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_place_search_matches_contract_fields() -> None:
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


def test_reverse_geocode_returns_place_envelope() -> None:
    response = client.get(
        "/api/places/reverse-geocode", params={"lat": -37.8183, "lng": 144.9671}
    )

    assert response.status_code == 200
    assert response.json()["data"]["latitude"] == -37.8183
    assert response.json()["data"]["longitude"] == 144.9671


def test_validation_errors_use_contract_error_envelope() -> None:
    response = client.get("/api/places/search", params={"query": ""})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Request validation failed."
    assert error["details"]
