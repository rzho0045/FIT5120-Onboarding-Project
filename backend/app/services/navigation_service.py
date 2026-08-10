"""Persisted navigation sessions, live conditions, progress, and route decisions."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from uuid import uuid4

from app.core.exceptions import ApplicationError, NavigationSessionExpiredError
from app.repositories.navigation_repository import NavigationRepository
from app.repositories.route_repository import RouteRepository
from app.schemas.common import CrowdLevel, ErrorCode, NavigationStatus, SensoryLoad
from app.schemas.navigation import (
    AlternativeRouteData,
    EndNavigationData,
    LocationUpdateRequest,
    NavigationSession,
    NavigationStartRequest,
)
from app.services.routing_service import build_fallback_route_options, conditions_at


class NavigationService:
    def __init__(
        self,
        repository: NavigationRepository,
        route_repository: RouteRepository | None = None,
    ) -> None:
        self._repository = repository
        self._route_repository = route_repository

    async def start(self, request: NavigationStartRequest) -> NavigationSession:
        """Create a session from the selected persisted route when available."""
        route = (
            await self._route_repository.get_by_id(request.journeyId, request.routeId)
            if self._route_repository
            else None
        )
        if self._route_repository and route is None:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "The selected route does not belong to this journey.",
                status_code=404,
                details={"journeyId": request.journeyId, "routeId": request.routeId},
            )
        first_step = route.steps[0] if route and route.steps else None
        second_step = route.steps[1] if route and len(route.steps) > 1 else None
        session = NavigationSession(
            id=f"session-{uuid4().hex[:12]}",
            selectedRouteId=request.routeId,
            instruction=first_step.instruction if first_step else "Continue straight",
            nextInstruction=second_step.instruction if second_step else None,
            remainingMinutes=route.durationMinutes if route else 24,
            remainingDistanceMetres=route.distanceMetres if route else 1800,
            sensoryLoad=route.sensoryLoad if route else SensoryLoad.LOW,
            crowdLevel=route.crowdExposure if route else CrowdLevel.LOW,
            currentStreet=first_step.streetName if first_step else "Walking route",
            currentStepIndex=0,
            updatedAt=datetime.now(timezone.utc),
        )
        return await self._repository.create(request.journeyId, session)

    async def get(self, session_id: str) -> NavigationSession:
        session = await self._repository.get(session_id)
        if session is None:
            raise NavigationSessionExpiredError(session_id)
        return session

    async def record_location(
        self, session_id: str, location: LocationUpdateRequest
    ) -> NavigationSession:
        """Refresh live sensory conditions using the nearest database location."""
        session = await self.get(session_id)
        journey_id = await self._repository.get_journey_id(session_id)
        route = (
            await self._route_repository.get_by_id(journey_id, session.selectedRouteId)
            if self._route_repository and journey_id
            else None
        )
        sensory_load, crowd_level, _ = await conditions_at(
            location.latitude, location.longitude
        )
        remaining_distance = session.remainingDistanceMetres
        if route:
            destination_longitude, destination_latitude = route.geometry.coordinates[-1]
            remaining_distance = min(
                remaining_distance,
                _haversine_metres(
                    location.latitude,
                    location.longitude,
                    destination_latitude,
                    destination_longitude,
                ),
            )
        arrived = remaining_distance <= 30
        updated = session.model_copy(
            update={
                "sensoryLoad": sensory_load,
                "crowdLevel": crowd_level,
                "remainingDistanceMetres": 0 if arrived else remaining_distance,
                "remainingMinutes": 0 if arrived else max(1, math.ceil(remaining_distance / 80)),
                "instruction": "You have arrived" if arrived else session.instruction,
                "nextInstruction": None if arrived else session.nextInstruction,
                "updatedAt": location.recordedAt,
            }
        )
        return await self._repository.update(updated)

    async def get_alternative(self, session_id: str) -> AlternativeRouteData:
        session = await self.get(session_id)
        journey_id = await self._repository.get_journey_id(session_id)
        routes = (
            await self._route_repository.list_by_journey(journey_id)
            if self._route_repository and journey_id
            else build_fallback_route_options()
        )
        if len(routes) < 2:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "No alternative route is available for this journey.",
                status_code=404,
            )
        current = next((route for route in routes if route.id == session.selectedRouteId), routes[0])
        candidates = [route for route in routes if route.id != current.id]
        exposure_rank = {SensoryLoad.LOW: 0, SensoryLoad.MODERATE: 1, SensoryLoad.HIGH: 2}
        ranking = lambda route: (exposure_rank[route.sensoryLoad], route.durationMinutes)
        alternative = min(candidates, key=ranking)
        lowest_exposure = min(routes, key=ranking)
        return AlternativeRouteData(
            current=current,
            alternative=alternative,
            lowestExposure=lowest_exposure,
            reason="crowd_above_preference",
        )

    async def accept_alternative(self, session_id: str, route_id: str) -> NavigationSession:
        session = await self.get(session_id)
        journey_id = await self._repository.get_journey_id(session_id)
        route = (
            await self._route_repository.get_by_id(journey_id, route_id)
            if self._route_repository and journey_id
            else next(
                (candidate for candidate in build_fallback_route_options() if candidate.id == route_id),
                None,
            )
        )
        if route is None:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "The selected alternative route does not exist.",
                status_code=404,
                details={"routeId": route_id},
            )
        updated = session.model_copy(
            update={
                "selectedRouteId": route_id,
                "remainingMinutes": route.durationMinutes,
                "remainingDistanceMetres": route.distanceMetres,
                "sensoryLoad": route.sensoryLoad,
                "crowdLevel": route.crowdExposure,
                "updatedAt": datetime.now(timezone.utc),
            }
        )
        return await self._repository.update(updated)

    async def keep_current(self, session_id: str) -> None:
        await self.get(session_id)

    async def simulate_crowd_alert(self, session_id: str) -> NavigationSession:
        """Set a deterministic high-crowd state for the assessed demo flow."""
        session = await self.get(session_id)
        updated = session.model_copy(
            update={
                "sensoryLoad": SensoryLoad.HIGH,
                "crowdLevel": CrowdLevel.HIGH,
                "updatedAt": datetime.now(timezone.utc),
            }
        )
        return await self._repository.update(updated)

    async def end(self, session_id: str) -> EndNavigationData:
        session = await self.get(session_id)
        ended_at = datetime.now(timezone.utc)
        result = EndNavigationData(
            id=session.id,
            status=NavigationStatus.ENDED,
            endedAt=ended_at,
        )
        await self._repository.delete(session_id)
        return result


def _haversine_metres(
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> int:
    phi_1, phi_2 = math.radians(latitude_1), math.radians(latitude_2)
    delta_phi = math.radians(latitude_2 - latitude_1)
    delta_lambda = math.radians(longitude_2 - longitude_1)
    a = math.sin(delta_phi / 2) ** 2 + (
        math.cos(phi_1) * math.cos(phi_2) * math.sin(delta_lambda / 2) ** 2
    )
    return round(6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))
