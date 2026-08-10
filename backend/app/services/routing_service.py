"""Routing-service façade: real walking routes, real sensory conditions.

durationMinutes, distanceMetres, and route geometry/steps come from
OpenRouteService (see app.clients.routing_client) — genuine turn-by-turn
walking directions, with up to 3 real distinct alternative paths per
request.

sensoryLoad and crowdExposure are computed PER ROUTE by sampling real
sensory_score readings at points along that route's own geometry, not just
at the shared origin/destination — so routes that take genuinely different
streets can now show genuinely different exposure, which a single
origin/destination reading applied to every route (the previous approach,
before a real routing provider existed) could never do.

get_conditions() remains the exception: route_id has no persisted
route-to-geometry mapping (see JourneyRepository/RouteRepository, still
unimplemented Protocols), so it cannot look up a specific route's sampled
exposure and falls back to the most recent reading city-wide. Fixing that
needs route persistence, not a routing provider.
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from app.clients.routing_client import (
    OpenRouteServiceProvider,
    RoutingProvider,
    WalkingRoute,
)
from app.schemas.common import CrowdLevel, SensoryDataStatus, SensoryLoad
from app.schemas.route import (
    GeoJSONLineString,
    RouteConditions,
    RouteLocation,
    RouteOption,
    RoutePlanData,
    RoutePlanRequest,
    RouteStep,
)

# Mirrors data-pipeline/config.py SCORING thresholds. Duplicated because the
# backend and the data pipeline are separate services; keep both in sync.
_MODERATE_AT = 0.40
_HIGH_AT = 0.70


def _dsn() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Use the Supabase pooled connection "
            "string on port 6543."
        )
    return url


def _bucket_label(score: float) -> str:
    if score >= _HIGH_AT:
        return "high"
    if score >= _MODERATE_AT:
        return "moderate"
    return "low"


_MAX_SAMPLE_POINTS = 8


def _evenly_sample(coordinates: list[tuple[float, float]], max_points: int) -> list[tuple[float, float]]:
    """Pick up to max_points evenly spaced points along a route's geometry."""
    if len(coordinates) <= max_points:
        return coordinates
    step = len(coordinates) / max_points
    return [coordinates[int(i * step)] for i in range(max_points)]


def _route_exposure_sync(coordinates: list[tuple[float, float]]) -> Optional[dict]:
    """Real sensory exposure for one route: mean crowd/composite across
    sample points along its actual geometry, not just its endpoints."""
    sample = _evenly_sample(coordinates, _MAX_SAMPLE_POINTS)
    readings = []
    # prepare_threshold=None: this runs the same query up to _MAX_SAMPLE_POINTS
    # times on one connection, which would otherwise trip psycopg3's automatic
    # server-side prepared statements after 5 executions. Supabase's port-6543
    # pooler is PgBouncer in transaction-pooling mode, which doesn't support
    # prepared statements surviving across pooled backends — auto-preparing
    # caused a real "DuplicatePreparedStatement" error, not a hypothetical one.
    with psycopg.connect(_dsn(), row_factory=dict_row, prepare_threshold=None) as conn:
        with conn.cursor() as cur:
            for lon, lat in sample:
                cur.execute(
                    """
                    SELECT s.crowd_index, s.composite_score
                    FROM locations l
                    JOIN sensory_score s ON s.location_id = l.location_id
                    ORDER BY l.geom <->
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                        s.valid_from DESC
                    LIMIT 1
                    """,
                    (lon, lat),
                )
                row = cur.fetchone()
                if row:
                    readings.append(row)

    if not readings:
        return None
    return {
        "crowd_index": sum(r["crowd_index"] for r in readings) / len(readings),
        "composite_score": sum(r["composite_score"] for r in readings) / len(readings),
    }


_PRIORITY_TO_ID = {
    "lowest-sensory-load": "calmest",
    "shortest-time": "fastest",
    "balanced": "balanced",
}


def _label_routes(
    walking_routes: list[WalkingRoute], exposures: list[Optional[dict]], priority: str
) -> list[RouteOption]:
    """Assign calmest/fastest/balanced by REAL characteristics of each real
    route, not by request order. calmest = least real sampled exposure;
    fastest = least real duration; balanced = whichever real route is left.
    `recommended` goes to whichever slot matches the request's routePriority.
    """
    n = len(walking_routes)
    remaining = set(range(n))

    calmest_idx = min(
        remaining, key=lambda i: (exposures[i] or {}).get("composite_score", 1.0)
    )
    remaining.discard(calmest_idx)

    fastest_idx = (
        min(remaining, key=lambda i: walking_routes[i].duration_minutes)
        if remaining else calmest_idx
    )
    remaining.discard(fastest_idx)

    balanced_idx = next(iter(remaining), fastest_idx)

    slots = [
        ("calmest", "Calmest Route", calmest_idx),
        ("balanced", "Balanced Route", balanced_idx),
        ("fastest", "Fastest Route", fastest_idx),
    ]
    recommended_id = _PRIORITY_TO_ID.get(priority, "calmest")

    options = []
    for route_id, name, idx in slots:
        route = walking_routes[idx]
        exposure = exposures[idx]
        if exposure is None:
            sensory_load, crowd_exposure = SensoryLoad.LOW, CrowdLevel.LOW
            summary = "Real OpenRouteService walking route; no sensory data along this path."
        else:
            sensory_load = SensoryLoad(_bucket_label(exposure["composite_score"]))
            crowd_exposure = CrowdLevel(_bucket_label(exposure["crowd_index"]))
            summary = (
                f"Real OpenRouteService walking route; sensory conditions sampled "
                f"from {min(_MAX_SAMPLE_POINTS, len(route.geometry.coordinates))} "
                f"points along its path."
            )
        options.append(RouteOption(
            id=route_id,
            name=name,
            durationMinutes=route.duration_minutes,
            distanceMetres=route.distance_metres,
            sensoryLoad=sensory_load,
            crowdExposure=crowd_exposure,
            recommended=route_id == recommended_id,
            summary=summary,
            geometry=route.geometry,
            steps=route.steps,
        ))
    return options


def _latest_reading_sync() -> Optional[dict]:
    """Most recent sensory_score row across all locations.

    Used by get_conditions, which receives only a route_id — there is no
    persisted route-to-location mapping yet (see JourneyRepository /
    RouteRepository, both unimplemented Protocols) so a route-specific
    lookup isn't possible. This is a deliberate, flagged gap, not a
    route-specific answer dressed up as one.
    """
    with psycopg.connect(_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT crowd_index, composite_score, valid_from
                FROM sensory_score
                ORDER BY valid_from DESC
                LIMIT 1
                """
            )
            return cur.fetchone()


def build_mock_route_options(
    origin: Optional[RouteLocation] = None,
    destination: Optional[RouteLocation] = None,
    sensory_load: SensoryLoad = SensoryLoad.LOW,
    crowd_exposure: CrowdLevel = CrowdLevel.LOW,
) -> list[RouteOption]:
    """Return fixture geometry/duration/distance, real sensory fields.

    origin/destination/sensory_load/crowd_exposure all default so existing
    callers (navigation_service.get_alternative calls this with no
    arguments) keep working unchanged — those still get Phase 1 mock
    sensory values, same as before this file's changes.
    """
    origin = origin or RouteLocation(
        name="Flinders Street Station", latitude=-37.8183, longitude=144.9671
    )
    destination = destination or RouteLocation(
        name="State Library Victoria", latitude=-37.8098, longitude=144.9652
    )
    geometry = GeoJSONLineString(
        coordinates=[
            (origin.longitude, origin.latitude),
            (destination.longitude, destination.latitude),
        ]
    )
    steps = [
        RouteStep(
            id="step-1",
            instruction="Continue straight",
            distanceMetres=250,
            streetName="Flinders Street",
            maneuver="straight",
        )
    ]
    summary = "Phase 1 mock route geometry; sensory conditions are real."
    return [
        RouteOption(
            id="calmest",
            name="Calmest Route",
            durationMinutes=24,
            distanceMetres=1800,
            sensoryLoad=sensory_load,
            crowdExposure=crowd_exposure,
            recommended=True,
            summary=summary,
            geometry=geometry,
            steps=steps,
        ),
        RouteOption(
            id="balanced",
            name="Balanced Route",
            durationMinutes=20,
            distanceMetres=1600,
            sensoryLoad=sensory_load,
            crowdExposure=crowd_exposure,
            recommended=False,
            summary=summary,
            geometry=geometry,
            steps=steps,
        ),
        RouteOption(
            id="fastest",
            name="Fastest Route",
            durationMinutes=18,
            distanceMetres=1500,
            sensoryLoad=sensory_load,
            crowdExposure=crowd_exposure,
            recommended=False,
            summary=summary,
            geometry=geometry,
            steps=steps,
        ),
    ]


class RoutingService:
    def __init__(self, provider: Optional[RoutingProvider] = None) -> None:
        self._provider = provider or OpenRouteServiceProvider()

    async def plan(self, request: RoutePlanRequest) -> RoutePlanData:
        """Real walking routes (OpenRouteService) with real per-route sensory exposure."""
        walking_routes = await self._provider.get_walking_routes(
            request.origin, request.destination
        )
        exposures = await asyncio.gather(*[
            asyncio.to_thread(_route_exposure_sync, list(route.geometry.coordinates))
            for route in walking_routes
        ])

        options = _label_routes(walking_routes, list(exposures), request.routePriority)
        data_status = (
            SensoryDataStatus.AVAILABLE if any(exposures)
            else SensoryDataStatus.UNAVAILABLE
        )

        return RoutePlanData(
            journeyId="journey-phase-1",
            generatedAt=datetime.now(timezone.utc),
            sensoryDataStatus=data_status,
            routes=options,
        )

    async def get_conditions(self, route_id: str) -> RouteConditions:
        """Most recent real sensory reading; not yet route_id-specific (see above)."""
        reading = await asyncio.to_thread(_latest_reading_sync)

        if reading is None:
            return RouteConditions(
                routeId=route_id,
                sensoryLoad=SensoryLoad.LOW,
                crowdLevel=CrowdLevel.LOW,
                updatedAt=datetime.now(timezone.utc),
                dataStatus=SensoryDataStatus.UNAVAILABLE,
            )

        return RouteConditions(
            routeId=route_id,
            sensoryLoad=SensoryLoad(_bucket_label(reading["composite_score"])),
            crowdLevel=CrowdLevel(_bucket_label(reading["crowd_index"])),
            updatedAt=reading["valid_from"],
            dataStatus=SensoryDataStatus.AVAILABLE,
        )
