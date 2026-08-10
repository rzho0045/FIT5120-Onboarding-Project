"""OpenRouteService response mapping tests without external network calls."""

from __future__ import annotations

import httpx
import pytest

from app.clients.routing_client import OpenRouteServiceProvider
from app.schemas.route import RouteLocation


@pytest.mark.asyncio
async def test_openrouteservice_geojson_maps_to_route_contract() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "test-key"
        assert request.url.path.endswith("/v2/directions/foot-walking/geojson")
        return httpx.Response(
            200,
            json={
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [
                                [144.9671, -37.8183],
                                [144.9652, -37.8098],
                            ],
                        },
                        "properties": {
                            "summary": {"distance": 1512.4, "duration": 935.1},
                            "segments": [
                                {
                                    "steps": [
                                        {
                                            "instruction": "Head north",
                                            "distance": 210.7,
                                            "name": "Swanston Street",
                                            "type": 11,
                                        }
                                    ]
                                }
                            ],
                        },
                    }
                ],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenRouteServiceProvider(
        "test-key", base_url="https://ors.test", client=client
    )
    routes = await provider.get_walking_routes(
        RouteLocation(name="Origin", latitude=-37.8183, longitude=144.9671),
        RouteLocation(name="Destination", latitude=-37.8098, longitude=144.9652),
    )
    await client.aclose()

    assert len(routes) == 1
    assert routes[0].distanceMetres == 1512
    assert routes[0].durationMinutes == 16
    assert routes[0].geometry.coordinates[0] == (144.9671, -37.8183)
    assert routes[0].steps[0].instruction == "Head north"
    assert routes[0].steps[0].streetName == "Swanston Street"
