"""Provider boundary for a future pedestrian-routing integration."""

from __future__ import annotations

from typing import Protocol

from app.schemas.route import RouteLocation, RouteOption


class RoutingProvider(Protocol):
    """Implement this interface when an approved routing provider is selected."""

    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation
    ) -> list[RouteOption]: ...
