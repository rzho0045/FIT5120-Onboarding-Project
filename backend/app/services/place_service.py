"""Phase 1 place-service façade with contract-compatible mock data."""

from __future__ import annotations

from typing import Optional

from app.clients.geocoding_client import GeocodingProvider
from app.schemas.place import Place


class PlaceService:
    def __init__(self, provider: Optional[GeocodingProvider] = None) -> None:
        self._provider = provider

    async def search(self, query: str) -> list[Place]:
        """Return a fixed example until a geocoding provider is approved."""
        _ = query
        return [
            Place(
                id="flinders",
                name="Flinders Street Station",
                address="Flinders St, Melbourne VIC 3000",
                latitude=-37.8183,
                longitude=144.9671,
                withinSupportedArea=True,
            )
        ]

    async def reverse_geocode(self, latitude: float, longitude: float) -> Place:
        """Echo valid coordinates in a clearly-labelled Phase 1 mock result."""
        return Place(
            id="mock-location",
            name="Mock Melbourne CBD location",
            address="Provider not configured",
            latitude=latitude,
            longitude=longitude,
            withinSupportedArea=True,
        )
