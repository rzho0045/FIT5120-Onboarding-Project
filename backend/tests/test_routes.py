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

    # Everything below is now a genuine OpenRouteService + sensory_score
    # query, not a fixture — real walking directions for a real Melbourne
    # CBD trip, so only shape/sanity is stable, not exact values (verified
    # 2026-08-10: this exact trip came back as 13-16 min, 1071-1306 m across
    # 3 real distinct paths).
    routes = data["routes"]
    assert 1 <= len(routes) <= 3
    assert {r["id"] for r in routes} <= {"calmest", "balanced", "fastest"}
    assert sum(r["recommended"] for r in routes) == 1

    route = routes[0]
    assert 1 <= route["durationMinutes"] <= 120
    assert 50 <= route["distanceMetres"] <= 10_000
    assert route["sensoryLoad"] in {"low", "moderate", "high"}
    assert route["crowdExposure"] in {"low", "moderate", "high"}

    # ORS snaps the route start to the nearest walkable path, so it won't be
    # the exact input coordinate — but it must be close (a few metres, not a
    # different suburb). GeoJSON order is [lon, lat].
    start_lon, start_lat = route["geometry"]["coordinates"][0]
    assert abs(start_lon - 144.9671) < 0.005
    assert abs(start_lat - (-37.8183)) < 0.005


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
