"""Minimal navigation-session façade; it deliberately omits navigation logic."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.core.exceptions import NavigationSessionExpiredError
from app.repositories.navigation_repository import NavigationRepository
from app.schemas.common import CrowdLevel, NavigationStatus, SensoryLoad
from app.schemas.navigation import (
    AlternativeRouteData,
    EndNavigationData,
    LocationUpdateData,
    NavigationSession,
    NavigationStartRequest,
)
from app.services.routing_service import build_mock_route_options


class NavigationService:
    def __init__(self, repository: NavigationRepository) -> None:
        self._repository = repository

    async def start(self, request: NavigationStartRequest) -> NavigationSession:
        """Create a process-local session with static instruction data."""
        session = NavigationSession(
            id=f"session-{uuid4().hex[:12]}",
            selectedRouteId=request.routeId,
            instruction="Continue straight",
            nextInstruction="Turn left at the next intersection",
            remainingMinutes=24,
            remainingDistanceMetres=1800,
            sensoryLoad=SensoryLoad.LOW,
            crowdLevel=CrowdLevel.LOW,
            currentStreet="Flinders Street",
            currentStepIndex=0,
            updatedAt=datetime.now(timezone.utc),
            status=NavigationStatus.ACTIVE,
        )
        return await self._repository.create(session)

    async def get(self, session_id: str) -> NavigationSession:
        session = await self._repository.get(session_id)
        if session is None:
            raise NavigationSessionExpiredError(session_id)
        return session

    async def record_location(self, session_id: str) -> LocationUpdateData:
        """Refresh a session timestamp only; no map matching happens in Phase 1."""
        session = await self.get(session_id)
        updated = session.model_copy(update={"updatedAt": datetime.now(timezone.utc)})
        await self._repository.update(updated)
        return LocationUpdateData(**updated.model_dump(), crowdAlert=None)

    async def get_alternative(self, session_id: str) -> AlternativeRouteData:
        session = await self.get(session_id)
        routes = build_mock_route_options()
        current = next((route for route in routes if route.id == session.selectedRouteId), routes[0])
        return AlternativeRouteData(
            current=current,
            alternative=routes[1],
            lowestExposure=routes[0],
            reason="crowd_above_preference",
        )

    async def accept_alternative(self, session_id: str, route_id: str) -> NavigationSession:
        session = await self.get(session_id)
        updated = session.model_copy(
            update={"selectedRouteId": route_id, "updatedAt": datetime.now(timezone.utc)}
        )
        return await self._repository.update(updated)

    async def keep_current(self, session_id: str) -> None:
        await self.get(session_id)

    async def end(self, session_id: str) -> EndNavigationData:
        session = await self.get(session_id)
        ended_at = datetime.now(timezone.utc)
        ended = session.model_copy(
            update={"status": NavigationStatus.ENDED, "updatedAt": ended_at}
        )
        await self._repository.update(ended)
        return EndNavigationData(id=ended.id, status=ended.status, endedAt=ended_at)
