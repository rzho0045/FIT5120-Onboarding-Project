"""Walking-directions provider boundary, and a real OpenRouteService client.

OpenRouteService's foot-walking profile, with alternative_routes requested
so calmest/balanced/fastest can be genuinely different real paths rather
than one fixture rendered three times. Verified against a real Melbourne
CBD trip (Flinders St Station -> State Library Victoria) on 2026-08-10:
three distinct routes came back, 1071-1306m, ~13-16 minutes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.schemas.route import GeoJSONLineString, RouteLocation, RouteStep

# HeiGIT announced api.openrouteservice.org is being replaced by
# api.heigit.org, but as of 2026-08-10 neither /ors nor the bare path at
# that new domain resolves (404) — not live yet. Revisit once the
# migration actually completes; openrouteservice.org still works.
ORS_BASE_URL = "https://api.openrouteservice.org"

# ORS turn-by-turn "type" codes -> a plain string for RouteStep.maneuver.
# See https://giscience.github.io/openrouteservice/api-reference/endpoints/directions/
_MANEUVER_TYPES = {
    0: "left", 1: "right", 2: "sharp-left", 3: "sharp-right",
    4: "slight-left", 5: "slight-right", 6: "straight", 7: "enter-roundabout",
    8: "exit-roundabout", 9: "u-turn", 10: "goal", 11: "depart",
    12: "keep-left", 13: "keep-right",
}


@dataclass
class WalkingRoute:
    """Raw path data from the provider — no sensory scoring here."""

    distance_metres: int
    duration_minutes: int
    geometry: GeoJSONLineString
    steps: list[RouteStep]


class RoutingProvider(Protocol):
    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation, alternatives: int = 3
    ) -> list[WalkingRoute]: ...


def _ors_api_key() -> str:
    key = os.environ.get("ORS_API_KEY")
    if not key:
        raise RuntimeError(
            "ORS_API_KEY is not set. Get a free key at openrouteservice.org "
            "(Dashboard -> Request a token -> Standard plan)."
        )
    return key


def _extract_steps(properties: dict) -> list[RouteStep]:
    steps: list[RouteStep] = []
    for segment in properties.get("segments", []):
        for step in segment.get("steps", []):
            steps.append(RouteStep(
                id=f"step-{len(steps) + 1}",
                instruction=step.get("instruction", ""),
                distanceMetres=round(step.get("distance", 0)),
                streetName=step.get("name") or "Unnamed path",
                maneuver=_MANEUVER_TYPES.get(step.get("type"), "straight"),
            ))
    return steps


class OpenRouteServiceProvider:
    """Real pedestrian directions via OpenRouteService."""

    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation, alternatives: int = 3
    ) -> list[WalkingRoute]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                f"{ORS_BASE_URL}/v2/directions/foot-walking/geojson",
                headers={"Authorization": _ors_api_key()},
                json={
                    "coordinates": [
                        [origin.longitude, origin.latitude],
                        [destination.longitude, destination.latitude],
                    ],
                    "alternative_routes": {
                        "target_count": alternatives,
                        "share_factor": 0.6,
                        "weight_factor": 1.4,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()

        routes = []
        for feature in data["features"]:
            props = feature["properties"]
            summary = props["summary"]
            routes.append(WalkingRoute(
                distance_metres=round(summary["distance"]),
                duration_minutes=max(1, round(summary["duration"] / 60)),
                geometry=GeoJSONLineString(
                    coordinates=[tuple(c) for c in feature["geometry"]["coordinates"]]
                ),
                steps=_extract_steps(props),
            ))
        return routes
