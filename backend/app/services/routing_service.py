"""Walking-route generation and PostGIS-backed sensory scoring.

OpenRouteService supplies street-network geometry when configured. Otherwise
the demo generates three distinct CBD path alternatives with calculated
distance and duration. In both modes each path is independently scored from
the latest sensor readings within 150 metres of its GeoJSON geometry.
"""

from __future__ import annotations

import asyncio
import json
import math
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from app.clients.routing_client import OpenRouteServiceProvider, RoutingProvider
from app.core.config import get_settings
from app.core.database import connect
from app.repositories.journey_repository import (
    JourneyRepository,
    PostgresJourneyRepository,
)
from app.repositories.route_repository import PostgresRouteRepository, RouteRepository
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


def _bucket_label(score: float) -> str:
    if score >= _HIGH_AT:
        return "high"
    if score >= _MODERATE_AT:
        return "moderate"
    return "low"


def _nearest_reading_sync(latitude: float, longitude: float) -> Optional[dict]:
    """Latest sensory_score row for the location nearest to (lat, lon)."""
    with connect() as conn:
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
    with connect() as conn:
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


def _stored_route_sync(route_id: str) -> Optional[RouteOption]:
    """Return the newest persisted route with this public route identifier."""
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.route_payload
                FROM route_options r
                JOIN journeys j USING (journey_id)
                WHERE r.route_id = %s
                ORDER BY j.generated_at DESC
                LIMIT 1
                """,
                (route_id,),
            )
            row = cur.fetchone()
    return RouteOption.model_validate(row["route_payload"]) if row else None


def _route_reading_sync(route: RouteOption) -> Optional[dict]:
    """Aggregate the latest readings near a route's actual GeoJSON path."""
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                WITH nearby AS (
                    SELECT location_id
                    FROM locations
                    WHERE ST_DWithin(
                        geom,
                        ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)::geography,
                        150
                    )
                )
                SELECT AVG(s.crowd_index) AS crowd_index,
                       AVG(s.composite_score) AS composite_score,
                       MAX(s.valid_from) AS valid_from
                FROM nearby n
                JOIN LATERAL (
                    SELECT crowd_index, composite_score, valid_from
                    FROM sensory_score
                    WHERE location_id = n.location_id
                    ORDER BY valid_from DESC
                    LIMIT 1
                ) s ON TRUE
                """,
                (json.dumps(route.geometry.model_dump(mode="json")),),
            )
            row = cur.fetchone()
            return row if row and row["composite_score"] is not None else None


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


async def conditions_at(
    latitude: float, longitude: float
) -> tuple[SensoryLoad, CrowdLevel, SensoryDataStatus]:
    """Return database-backed conditions nearest to a live user position."""
    reading = await asyncio.to_thread(_nearest_reading_sync, latitude, longitude)
    return _combine_readings(reading)


def build_fallback_route_options(
    origin: Optional[RouteLocation] = None,
    destination: Optional[RouteLocation] = None,
    sensory_load: SensoryLoad = SensoryLoad.LOW,
    crowd_exposure: CrowdLevel = CrowdLevel.LOW,
) -> list[RouteOption]:
    """Build deterministic route alternatives when no provider key is set."""
    origin = origin or RouteLocation(
        name="Flinders Street Station", latitude=-37.8183, longitude=144.9671
    )
    destination = destination or RouteLocation(
        name="State Library Victoria", latitude=-37.8098, longitude=144.9652
    )
    midpoint = (
        (origin.longitude + destination.longitude) / 2,
        (origin.latitude + destination.latitude) / 2,
    )
    variants = (
        ("calmest", "Calmest Route", -0.0018, 0.0010),
        ("balanced", "Balanced Route", 0.0010, 0.0004),
        ("fastest", "Fastest Route", 0.0, 0.0),
    )

    def distance_metres(points: list[tuple[float, float]]) -> int:
        total = 0.0
        for (lon1, lat1), (lon2, lat2) in zip(points, points[1:]):
            phi1, phi2 = math.radians(lat1), math.radians(lat2)
            d_phi = math.radians(lat2 - lat1)
            d_lambda = math.radians(lon2 - lon1)
            a = math.sin(d_phi / 2) ** 2 + (
                math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
            )
            total += 6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return round(total)

    routes = []
    for route_id, name, lon_offset, lat_offset in variants:
        coordinates = [(origin.longitude, origin.latitude)]
        if lon_offset or lat_offset:
            coordinates.append((midpoint[0] + lon_offset, midpoint[1] + lat_offset))
        coordinates.append((destination.longitude, destination.latitude))
        distance = distance_metres(coordinates)
        routes.append(
            RouteOption(
                id=route_id,
                name=name,
                durationMinutes=max(1, math.ceil(distance / 80)),
                distanceMetres=distance,
                sensoryLoad=sensory_load,
                crowdExposure=crowd_exposure,
                recommended=route_id == "calmest",
                summary="Walking route evaluated against nearby sensory sensors.",
                geometry=GeoJSONLineString(coordinates=coordinates),
                steps=[
                    RouteStep(
                        id=f"{route_id}-step-1",
                        instruction=f"Walk toward {destination.name}",
                        distanceMetres=distance,
                        streetName="Melbourne CBD walking route",
                        maneuver="continue",
                    )
                ],
            )
        )
    return routes


class RoutingService:
    def __init__(
        self,
        provider: Optional[RoutingProvider] = None,
        journey_repository: Optional[JourneyRepository] = None,
        route_repository: Optional[RouteRepository] = None,
    ) -> None:
        settings = get_settings()
        self._provider = provider or (
            OpenRouteServiceProvider(settings.openrouteservice_api_key)
            if settings.openrouteservice_api_key
            else None
        )
        self._journey_repository = journey_repository or (
            PostgresJourneyRepository() if settings.database_url else None
        )
        self._route_repository = route_repository or (
            PostgresRouteRepository() if settings.database_url else None
        )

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

        routes = (
            await self._provider.get_walking_routes(request.origin, request.destination)
            if self._provider
            else build_fallback_route_options(request.origin, request.destination)
        )
        route_readings = await asyncio.gather(
            *(asyncio.to_thread(_route_reading_sync, route) for route in routes)
        )
        scored_routes = []
        raw_scores = []
        for route, reading in zip(routes, route_readings):
            route_load, route_crowd, _ = _combine_readings(reading)
            if reading is None:
                route_load, route_crowd = sensory_load, crowd_exposure
            scored_routes.append(
                route.model_copy(
                    update={"sensoryLoad": route_load, "crowdExposure": route_crowd}
                )
            )
            raw_scores.append(
                float(reading["composite_score"]) if reading else 1.0
            )

        if request.routePriority.value == "shortest-time":
            recommended_index = min(
                range(len(scored_routes)),
                key=lambda index: scored_routes[index].durationMinutes,
            )
        elif request.routePriority.value == "balanced":
            max_duration = max(route.durationMinutes for route in scored_routes) or 1
            recommended_index = min(
                range(len(scored_routes)),
                key=lambda index: raw_scores[index] * 0.6
                + (scored_routes[index].durationMinutes / max_duration) * 0.4,
            )
        else:
            recommended_index = min(range(len(scored_routes)), key=raw_scores.__getitem__)
        routes = [
            route.model_copy(update={"recommended": index == recommended_index})
            for index, route in enumerate(scored_routes)
        ]

        result = RoutePlanData(
            journeyId=f"journey-{uuid4().hex[:16]}",
            generatedAt=datetime.now(timezone.utc),
            sensoryDataStatus=data_status,
            routes=routes,
        )
        if self._journey_repository and self._route_repository:
            await self._journey_repository.save(request, result)
            await self._route_repository.save_many(result.journeyId, routes)
        return result

    async def get_conditions(self, route_id: str) -> RouteConditions:
        """Refresh sensory conditions along the newest persisted route path."""
        route = await asyncio.to_thread(_stored_route_sync, route_id)
        reading = await asyncio.to_thread(
            _route_reading_sync, route
        ) if route else await asyncio.to_thread(_latest_reading_sync)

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
