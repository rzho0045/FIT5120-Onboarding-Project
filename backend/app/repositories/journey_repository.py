"""Future persistence boundary for route-planning journey requests/results.

No concrete implementation is required for the database-free test branch. The
protocol records the operations a PostgreSQL repository must provide later.
"""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.route import RoutePlanData, RoutePlanRequest


class JourneyRepository(Protocol):
    """Persist and retrieve a planned journey independently of storage technology."""
    async def save(self, request: RoutePlanRequest, result: RoutePlanData) -> None:
        """Persist the request together with its generated route-plan result."""
        ...

    async def get(self, journey_id: str) -> Optional[RoutePlanData]:
        """Return a saved plan, or ``None`` when no journey has that ID."""
        ...
