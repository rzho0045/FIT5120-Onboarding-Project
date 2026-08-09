"""Structural interface for a future external geocoding provider.

Application services depend on this protocol rather than on a vendor SDK. An
adapter can therefore handle credentials, quotas, timeouts, retries, and response
normalisation without changing API routes or public schemas.
"""

from __future__ import annotations

from typing import Protocol

from app.schemas.place import Place


class GeocodingProvider(Protocol):
    """Operations every approved geocoding adapter must implement."""

    async def search_places(self, query: str) -> list[Place]:
        """Return normalised suggestions for a free-text place query."""
        ...

    async def reverse_geocode(self, latitude: float, longitude: float) -> Place:
        """Resolve WGS84 coordinates into the canonical Place schema."""
        ...
