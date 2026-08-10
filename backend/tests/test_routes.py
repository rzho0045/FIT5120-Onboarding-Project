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
    assert route["durationMinutes"] > 0
    assert route["distanceMetres"] > 0
    assert route["geometry"]["coordinates"][0] == [144.9671, -37.8183]
    # sensoryLoad/crowdExposure are real queries against current data now,
    # so only their shape is stable, not a specific value.
    assert route["sensoryLoad"] in {"low", "moderate", "high"}
    assert route["crowdExposure"] in {"low", "moderate", "high"}
    assert len(data["routes"]) == 3
    assert len({tuple(map(tuple, r["geometry"]["coordinates"])) for r in data["routes"]}) == 3
    assert sum(1 for r in data["routes"] if r["recommended"]) == 1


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


def test_shortest_time_priority_recommends_the_fastest_generated_route() -> None:
    request = {**ROUTE_REQUEST, "routePriority": "shortest-time"}
    response = client.post("/api/routes/plan", json=request)

    assert response.status_code == 200
    routes = response.json()["data"]["routes"]
    recommended = next(route for route in routes if route["recommended"])
    assert recommended["durationMinutes"] == min(
        route["durationMinutes"] for route in routes
    )
