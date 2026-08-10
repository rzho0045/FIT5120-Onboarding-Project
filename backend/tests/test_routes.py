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
    # sensoryDataStatus is structurally "available" here: every location in
    # locations was CBD-filtered on load, so a nearest-neighbour match always
    # succeeds for CBD coordinates like these regardless of live data drift.
    assert data["sensoryDataStatus"] == "available"
    route = data["routes"][0]
    # Duration/distance/geometry are still Phase 1 mock fixtures (no routing
    # provider yet — see routing_service.py), so these stay fixed values.
    assert route["durationMinutes"] == 24
    assert route["distanceMetres"] == 1800
    assert route["geometry"]["coordinates"][0] == [144.9671, -37.8183]
    # sensoryLoad/crowdExposure are real queries against current data now,
    # so only their shape is stable, not a specific value.
    assert route["sensoryLoad"] in {"low", "moderate", "high"}
    assert route["crowdExposure"] in {"low", "moderate", "high"}
    # All three mock route options currently share one real reading, since
    # there's no per-route path to differentiate them by yet.
    loads = {r["sensoryLoad"] for r in data["routes"]}
    exposures = {r["crowdExposure"] for r in data["routes"]}
    assert loads == {route["sensoryLoad"]}
    assert exposures == {route["crowdExposure"]}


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
