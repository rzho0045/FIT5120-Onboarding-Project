"""Future persistence boundary for generated route options."""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.route import RouteOption


class RouteRepository(Protocol):
    async def save_many(self, journey_id: str, routes: list[RouteOption]) -> None: ...

    async def get_by_id(self, route_id: str) -> Optional[RouteOption]: ...
