"""Phase 1 routing-service façade with no provider or scoring logic."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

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


def build_mock_route_options(
    origin: Optional[RouteLocation] = None, destination: Optional[RouteLocation] = None
) -> list[RouteOption]:
    """Return stable contract fixtures without calculating a real route."""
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
    return [
        RouteOption(
            id="calmest",
            name="Calmest Route",
            durationMinutes=24,
            distanceMetres=1800,
            sensoryLoad=SensoryLoad.LOW,
            crowdExposure=CrowdLevel.LOW,
            recommended=True,
            summary="Phase 1 mock route with low sensory load.",
            geometry=geometry,
            steps=steps,
        ),
        RouteOption(
            id="balanced",
            name="Balanced Route",
            durationMinutes=20,
            distanceMetres=1600,
            sensoryLoad=SensoryLoad.MODERATE,
            crowdExposure=CrowdLevel.MODERATE,
            recommended=False,
            summary="Phase 1 mock route balancing travel time and exposure.",
            geometry=geometry,
            steps=steps,
        ),
        RouteOption(
            id="fastest",
            name="Fastest Route",
            durationMinutes=18,
            distanceMetres=1500,
            sensoryLoad=SensoryLoad.HIGH,
            crowdExposure=CrowdLevel.HIGH,
            recommended=False,
            summary="Phase 1 mock route prioritising travel time.",
            geometry=geometry,
            steps=steps,
        ),
    ]


class RoutingService:
    def __init__(self, provider: Optional[RoutingProvider] = None) -> None:
        self._provider = provider

    async def plan(self, request: RoutePlanRequest) -> RoutePlanData:
        """Return static route fixtures; no provider or sensory model is invoked."""
        return RoutePlanData(
            journeyId="journey-phase-1",
            generatedAt=datetime.now(timezone.utc),
            sensoryDataStatus=SensoryDataStatus.AVAILABLE,
            routes=build_mock_route_options(request.origin, request.destination),
        )

    async def get_conditions(self, route_id: str) -> RouteConditions:
        """Return a static condition record until a sensory-data source exists."""
        return RouteConditions(
            routeId=route_id,
            sensoryLoad=SensoryLoad.LOW,
            crowdLevel=CrowdLevel.LOW,
            updatedAt=datetime.now(timezone.utc),
            dataStatus=SensoryDataStatus.AVAILABLE,
        )
