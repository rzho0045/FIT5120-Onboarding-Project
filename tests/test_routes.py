"""Contract tests for route planning, fields, enums, and GeoJSON coordinates."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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


def test_route_conditions_match_contract_fields() -> None:
    response = client.get("/api/routes/calmest/conditions")

    assert response.status_code == 200
    assert set(response.json()["data"]) == {
        "routeId",
        "sensoryLoad",
        "crowdLevel",
        "updatedAt",
        "dataStatus",
    }
