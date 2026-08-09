"""Structural interface for a future pedestrian-routing provider.

An adapter will own vendor authentication, request timeouts, retries, and response
conversion. The rest of the backend consumes only canonical route schemas.
"""

from __future__ import annotations

from typing import Protocol

from app.schemas.route import RouteLocation, RouteOption


class RoutingProvider(Protocol):
    """Operations every approved walking-route adapter must implement."""

    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation
    ) -> list[RouteOption]:
        """Return normalised walking-route candidates between two places."""
        ...
