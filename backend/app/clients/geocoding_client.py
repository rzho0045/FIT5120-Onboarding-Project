"""Provider boundary for a future geocoding integration."""

from __future__ import annotations

from typing import Protocol

from app.schemas.place import Place


class GeocodingProvider(Protocol):
    """Implement this interface when an approved provider is selected."""

    async def search_places(self, query: str) -> list[Place]: ...

    async def reverse_geocode(self, latitude: float, longitude: float) -> Place: ...
