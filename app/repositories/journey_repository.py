"""Future persistence boundary for route-planning journeys."""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.route import RoutePlanData, RoutePlanRequest


class JourneyRepository(Protocol):
    async def save(self, request: RoutePlanRequest, result: RoutePlanData) -> None: ...

    async def get(self, journey_id: str) -> Optional[RoutePlanData]: ...
