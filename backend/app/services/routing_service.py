"""Phase 1 routing-service façade: mock route geometry, real sensory conditions.

durationMinutes, distanceMetres, and route geometry/steps remain fixed
Phase 1 fixtures — there is no approved routing provider (see
RoutingProvider) and the Supabase database has pedestrian sensor points,
not a street network, so genuine turn-by-turn walking directions cannot be
computed from it yet.

sensoryLoad, crowdExposure, and sensoryDataStatus ARE real: they come from
the nearest known sensor location's latest sensory_score reading, taken for
both the origin and the destination. All three mock route options currently
carry the SAME real reading — there is no real per-route path yet to give
them genuinely different exposure, so pretending otherwise (as the old
per-route low/moderate/high mock did) would be a fabricated distinction.
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from app.clients.routing_client import RoutingProvider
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


def _nearest_reading_sync(latitude: float, longitude: float) -> Optional[dict]:
    """Latest sensory_score row for the location nearest to (lat, lon)."""
    with psycopg.connect(_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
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
                (longitude, latitude),
            )
            return cur.fetchone()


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


def _combine_readings(
    *readings: Optional[dict],
) -> tuple[SensoryLoad, CrowdLevel, SensoryDataStatus]:
    """Combine origin/destination readings conservatively.

    Takes the more sensorially loaded of the two ends, since that is the
    worse direction to be wrong in for someone trying to avoid crowds and
    noise (same principle as the data pipeline's live-count handling).
    """
    present = [r for r in readings if r is not None]
    if not present:
        return SensoryLoad.LOW, CrowdLevel.LOW, SensoryDataStatus.UNAVAILABLE

    worst_composite = max(r["composite_score"] for r in present)
    worst_crowd = max(r["crowd_index"] for r in present)
    return (
        SensoryLoad(_bucket_label(worst_composite)),
        CrowdLevel(_bucket_label(worst_crowd)),
        SensoryDataStatus.AVAILABLE,
    )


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
        self._provider = provider

    async def plan(self, request: RoutePlanRequest) -> RoutePlanData:
        """Mock route fixtures, carrying real sensory conditions."""
        origin_reading, destination_reading = await asyncio.gather(
            asyncio.to_thread(
                _nearest_reading_sync,
                request.origin.latitude,
                request.origin.longitude,
            ),
            asyncio.to_thread(
                _nearest_reading_sync,
                request.destination.latitude,
                request.destination.longitude,
            ),
        )
        sensory_load, crowd_exposure, data_status = _combine_readings(
            origin_reading, destination_reading
        )

        return RoutePlanData(
            journeyId="journey-phase-1",
            generatedAt=datetime.now(timezone.utc),
            sensoryDataStatus=data_status,
            routes=build_mock_route_options(
                request.origin, request.destination, sensory_load, crowd_exposure
            ),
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
