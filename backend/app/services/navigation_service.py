"""Run a deterministic, process-local navigation lifecycle for integration tests.

This service models production state transitions without claiming to perform GPS
map matching. Location updates advance fixed amounts so the real frontend HTTP flow
can trigger a crowd alert reliably. Storage remains behind a repository protocol.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.core.exceptions import ApplicationError, NavigationSessionExpiredError
from app.repositories.navigation_repository import NavigationRepository
from app.schemas.common import CrowdLevel, ErrorCode, NavigationStatus, SensoryLoad
from app.schemas.navigation import (
    AlternativeRouteData,
    EndNavigationData,
    NavigationSession,
    NavigationStartRequest,
    LocationUpdateRequest,
)
from app.services.routing_service import build_mock_route_options


class NavigationService:
    """Coordinate navigation rules independently from HTTP and storage details."""
    def __init__(self, repository: NavigationRepository) -> None:
        self._repository = repository

    async def start(self, request: NavigationStartRequest) -> NavigationSession:
        """Validate a route and persist a new active session in process memory."""
        # Validate first so stale or fabricated route IDs cannot start navigation.
        route = next(
            (item for item in build_mock_route_options() if item.id == request.routeId),
            None,
        )
        if route is None:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "The selected route does not exist.",
                status_code=404,
                details={"routeId": request.routeId},
            )
        # Initialise time, distance, and sensory state from the chosen route.
        session = NavigationSession(
            id=f"session-{uuid4().hex[:12]}",
            selectedRouteId=request.routeId,
            instruction="Continue straight",
            nextInstruction="Turn left at the next intersection",
            remainingMinutes=route.durationMinutes,
            remainingDistanceMetres=route.distanceMetres,
            sensoryLoad=route.sensoryLoad,
            crowdLevel=route.crowdExposure,
            currentStreet=route.steps[0].streetName,
            currentStepIndex=0,
            updatedAt=datetime.now(timezone.utc),
        )
        return await self._repository.create(session)

    async def get(self, session_id: str) -> NavigationSession:
        """Return one session or raise the stable missing-session error."""
        session = await self._repository.get(session_id)
        if session is None:
            raise NavigationSessionExpiredError(session_id)
        return session

    async def record_location(
        self, session_id: str, payload: LocationUpdateRequest
    ) -> NavigationSession:
        """Advance deterministic navigation progress for local integration.

        Each update advances one step and removes fixed time/distance. The second
        update raises crowd and sensory levels, allowing an automated test to request
        an alternative route through the same endpoints used by the UI.
        """
        session = await self.get(session_id)
        if session.status != NavigationStatus.ACTIVE:
            raise ApplicationError(
                ErrorCode.NAVIGATION_SESSION_EXPIRED,
                "The navigation session is no longer active.",
                status_code=409,
                details={"sessionId": session_id},
            )
        # Clamp the index so repeated updates remain valid and deterministic.
        next_step = min(session.currentStepIndex + 1, 2)
        remaining_distance = max(0, session.remainingDistanceMetres - 250)
        remaining_minutes = max(0, session.remainingMinutes - 3)
        high_crowd = next_step >= 2
        updated = session.model_copy(
            update={
                "instruction": "Turn left onto Little Collins Street" if next_step == 1 else "Continue to your destination",
                "nextInstruction": "Continue for 350 m" if next_step == 1 else None,
                "remainingMinutes": remaining_minutes,
                "remainingDistanceMetres": remaining_distance,
                "sensoryLoad": SensoryLoad.HIGH if high_crowd else session.sensoryLoad,
                "crowdLevel": CrowdLevel.HIGH if high_crowd else session.crowdLevel,
                "currentStreet": "Little Collins Street" if next_step == 1 else "Swanston Street",
                "currentStepIndex": next_step,
                "status": NavigationStatus.COMPLETED if remaining_distance == 0 else NavigationStatus.ACTIVE,
                "updatedAt": payload.recordedAt,
            }
        )
        return await self._repository.update(updated)

    async def get_alternative(self, session_id: str) -> AlternativeRouteData:
        """Return deterministic comparison options for the active session."""
        session = await self.get(session_id)
        routes = build_mock_route_options()
        # The fallback protects old in-memory sessions during local code reloads.
        current = next((route for route in routes if route.id == session.selectedRouteId), routes[0])
        return AlternativeRouteData(
            current=current,
            alternative=routes[1],
            lowestExposure=routes[0],
            reason="crowd_above_preference",
        )

    async def accept_alternative(self, session_id: str, route_id: str) -> NavigationSession:
        """Validate and apply a route choice, then reset route-specific progress."""
        session = await self.get(session_id)
        route = next((item for item in build_mock_route_options() if item.id == route_id), None)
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
                "instruction": route.steps[0].instruction,
                "nextInstruction": route.steps[1].instruction,
                "remainingMinutes": route.durationMinutes,
                "remainingDistanceMetres": route.distanceMetres,
                "sensoryLoad": route.sensoryLoad,
                "crowdLevel": route.crowdExposure,
                "currentStreet": route.steps[0].streetName,
                "currentStepIndex": 0,
                "updatedAt": datetime.now(timezone.utc),
            }
        )
        return await self._repository.update(updated)

    async def keep_current(self, session_id: str) -> None:
        """Validate a keep-current decision without changing route state."""
        await self.get(session_id)

    async def end(self, session_id: str) -> EndNavigationData:
        """Persist the ended lifecycle state and return its timestamp."""
        session = await self.get(session_id)
        ended_at = datetime.now(timezone.utc)
        await self._repository.update(
            session.model_copy(
                update={"status": NavigationStatus.ENDED, "updatedAt": ended_at}
            )
        )
        return EndNavigationData(
            id=session.id,
            status=NavigationStatus.ENDED,
            endedAt=ended_at,
        )
