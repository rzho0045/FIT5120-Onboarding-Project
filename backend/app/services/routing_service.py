"""Create deterministic route options for database-free integration testing.

The generated lines are not road-network routes. They provide contract-correct,
visually distinct GeoJSON and stable metrics so every frontend route state can be
exercised. ``RoutingProvider`` remains the seam for production pedestrian routing.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.clients.routing_client import RoutingProvider
from app.core.exceptions import ApplicationError
from app.schemas.common import CrowdLevel, ErrorCode, SensoryDataStatus, SensoryLoad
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
    """Build three stable candidate routes between optional endpoints.

    Every route uses the requested endpoints and a distinct midpoint. This produces
    visible alternatives on Leaflet while preserving GeoJSON coordinate order.
    """
    origin = origin or RouteLocation(
        name="Flinders Street Station", latitude=-37.8183, longitude=144.9671
    )
    destination = destination or RouteLocation(
        name="State Library Victoria", latitude=-37.8098, longitude=144.9652
    )
    # A route-specific midpoint offset creates distinguishable demonstration lines
    # without pretending to perform real road-network calculation.
    midpoint_latitude = (origin.latitude + destination.latitude) / 2
    midpoint_longitude = (origin.longitude + destination.longitude) / 2

    def geometry(offset_latitude: float, offset_longitude: float) -> GeoJSONLineString:
        """Create one three-point LineString in [longitude, latitude] order."""
        return GeoJSONLineString(
            coordinates=[
                (origin.longitude, origin.latitude),
                (midpoint_longitude + offset_longitude, midpoint_latitude + offset_latitude),
                (destination.longitude, destination.latitude),
            ]
        )

    def steps(street_name: str) -> list[RouteStep]:
        """Create deterministic instructions for the selected mock corridor."""
        return [
            RouteStep(
                id="step-1",
                instruction=f"Continue towards {street_name}",
                distanceMetres=250,
                streetName=street_name,
                maneuver="straight",
            ),
            RouteStep(
                id="step-2",
                instruction="Continue to your destination",
                distanceMetres=350,
                streetName="Swanston Street",
                maneuver="straight",
            ),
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
            geometry=geometry(0.0006, -0.0014),
            steps=steps("Queen Street"),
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
            geometry=geometry(0.0, -0.0003),
            steps=steps("Elizabeth Street"),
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
            geometry=geometry(-0.0005, 0.0006),
            steps=steps("Swanston Street"),
        ),
    ]


class RoutingService:
    """Validate route requests and expose a replaceable planning boundary."""
    def __init__(self, provider: Optional[RoutingProvider] = None) -> None:
        self._provider = provider

    async def plan(self, request: RoutePlanRequest) -> RoutePlanData:
        """Return static route fixtures; no provider or sensory model is invoked."""
        # Reject a zero-length journey explicitly; otherwise frontend location
        # selection bugs can appear to succeed with a meaningless route.
        if (
            request.origin.latitude == request.destination.latitude
            and request.origin.longitude == request.destination.longitude
        ):
            raise ApplicationError(
                ErrorCode.VALIDATION_ERROR,
                "Origin and destination must be different locations.",
                status_code=422,
            )
        return RoutePlanData(
            journeyId="journey-phase-1",
            generatedAt=datetime.now(timezone.utc),
            sensoryDataStatus=SensoryDataStatus.AVAILABLE,
            routes=build_mock_route_options(request.origin, request.destination),
        )

    async def get_conditions(self, route_id: str) -> RouteConditions:
        """Return a static condition record until a sensory-data source exists."""
        # Rebuilding fixtures provides the same lookup semantics that a future
        # RouteRepository will implement against persistent records.
        route = next((item for item in build_mock_route_options() if item.id == route_id), None)
        if route is None:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "The requested route does not exist.",
                status_code=404,
                details={"routeId": route_id},
            )
        return RouteConditions(
            routeId=route_id,
            sensoryLoad=route.sensoryLoad,
            crowdLevel=route.crowdExposure,
            updatedAt=datetime.now(timezone.utc),
            dataStatus=SensoryDataStatus.AVAILABLE,
        )
