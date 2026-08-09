"""Provide deterministic place search until a geocoding provider is connected.

The service owns the fixture list rather than exposing fixture details to the API
router. This keeps the HTTP contract unchanged when a real provider is introduced.
Deterministic results also make local development and browser tests repeatable.
"""

from __future__ import annotations

from typing import Optional

from app.clients.geocoding_client import GeocodingProvider
from app.schemas.place import Place


class PlaceService:
    """Coordinate place operations through an optional provider boundary.

    ``provider`` marks the production integration seam. It remains unused until the
    team selects a geocoding source and defines credentials and quota handling.
    """
    def __init__(self, provider: Optional[GeocodingProvider] = None) -> None:
        self._provider = provider

    async def search(self, query: str) -> list[Place]:
        """Search deterministic Melbourne CBD fixtures for local integration."""
        # These fixtures are intentionally distinct so an integration journey can
        # select different origins and destinations without a database.
        places = [
            Place(
                id="flinders",
                name="Flinders Street Station",
                address="Flinders St, Melbourne VIC 3000",
                latitude=-37.8183,
                longitude=144.9671,
                withinSupportedArea=True,
            ),
            Place(
                id="library",
                name="State Library Victoria",
                address="328 Swanston St, Melbourne VIC 3000",
                latitude=-37.8098,
                longitude=144.9652,
                withinSupportedArea=True,
            ),
            Place(
                id="central",
                name="Melbourne Central",
                address="Cnr La Trobe & Swanston St, Melbourne VIC 3000",
                latitude=-37.8102,
                longitude=144.9628,
                withinSupportedArea=True,
            ),
            Place(
                id="fed-square",
                name="Federation Square",
                address="Swanston St, Melbourne VIC 3000",
                latitude=-37.8179,
                longitude=144.9691,
                withinSupportedArea=True,
            ),
        ]
        # ``casefold`` provides stronger case-insensitive matching than ``lower``.
        # FastAPI has already validated query length at the HTTP boundary.
        normalised = query.strip().casefold()
        return [
            place
            for place in places
            if normalised in f"{place.name} {place.address}".casefold()
        ]

    async def reverse_geocode(self, latitude: float, longitude: float) -> Place:
        """Echo valid coordinates in a clearly labelled integration result.

        This exercises browser geolocation and the full HTTP contract even though
        no provider is available to resolve a real address yet.
        """
        return Place(
            id="mock-location",
            name="Mock Melbourne CBD location",
            address="Provider not configured",
            latitude=latitude,
            longitude=longitude,
            withinSupportedArea=True,
        )
