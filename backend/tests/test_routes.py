"""Verify route-planning DTOs, GeoJSON, validation, and condition lookup.

Exact fixture metrics make regressions visible while geometry assertions protect
the longitude/latitude order required by GeoJSON and converted by Leaflet.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# Shared request represents the primary E2E journey and keeps tests concise.
ROUTE_REQUEST = {
    "origin": {
        "name": "Flinders Street Station",
        "latitude": -37.8183,
        "longitude": 144.9671,
    },
    "destination": {
        "name": "State Library Victoria",
        "latitude": -37.8098,
        "longitude": 144.9652,
    },
    "preferredCrowdLevel": "low",
    "routePriority": "lowest-sensory-load",
}


def test_route_plan_uses_contract_names_enums_and_geojson_order() -> None:
    """Planning must return three distinct, contract-correct candidate routes."""
    response = client.post("/api/routes/plan", json=ROUTE_REQUEST)

    assert response.status_code == 200
    data = response.json()["data"]
    assert set(data) == {"journeyId", "generatedAt", "sensoryDataStatus", "routes"}
    assert data["sensoryDataStatus"] == "available"
    route = data["routes"][0]
    assert route["durationMinutes"] == 24
    assert route["distanceMetres"] == 1800
    assert route["sensoryLoad"] == "low"
    assert route["crowdExposure"] == "low"
    assert route["geometry"]["coordinates"][0] == [144.9671, -37.8183]
    assert len(route["geometry"]["coordinates"]) == 3
    assert len({tuple(item["geometry"]["coordinates"][1]) for item in data["routes"]}) == 3


def test_route_conditions_match_contract_fields() -> None:
    """Known routes return conditions; fabricated identifiers return a typed 404."""
    response = client.get("/api/routes/calmest/conditions")

    assert response.status_code == 200
    assert set(response.json()["data"]) == {
        "routeId",
        "sensoryLoad",
        "crowdLevel",
        "updatedAt",
        "dataStatus",
    }

    missing = client.get("/api/routes/not-a-route/conditions")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NO_ROUTE_FOUND"


def test_route_plan_rejects_identical_locations() -> None:
    """A zero-length journey must fail before any meaningless route is generated."""
    request = {**ROUTE_REQUEST, "destination": ROUTE_REQUEST["origin"]}
    response = client.post("/api/routes/plan", json=request)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
