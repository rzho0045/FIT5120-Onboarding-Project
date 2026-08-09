"""Future persistence boundary for generated route options.

The integration branch rebuilds deterministic routes on demand. A production
implementation will persist GeoJSON, metrics, steps, and sensory classifications.
"""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.route import RouteOption


class RouteRepository(Protocol):
    """Persist and retrieve canonical route options without exposing SQL details."""

    async def save_many(self, journey_id: str, routes: list[RouteOption]) -> None:
        """Store every candidate generated for one planned journey."""
        ...

    async def get_by_id(self, route_id: str) -> Optional[RouteOption]:
        """Return one route by public ID, or ``None`` when it is unknown."""
        ...
