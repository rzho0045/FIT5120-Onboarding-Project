"""Place-service façade backed by real queries against the Supabase database.

Search and reverse-geocode both read the `locations` table populated by the
data pipeline — 113 CBD pedestrian sensor locations, not a full address
database. There is no geocoding provider configured (see
GeocodingProvider), so results are limited to known sensor locations and
their names, not arbitrary street addresses.
"""

from __future__ import annotations

import asyncio
import os
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from app.clients.geocoding_client import GeocodingProvider
from app.schemas.place import Place

# Mirrors data-pipeline/config.py CBD_BBOX — the same box locations were
# filtered to before loading. Duplicated because the backend and the data
# pipeline are separate services; keep both in sync if the box changes.
_CBD_BBOX = {
    "lat_min": -37.8270,
    "lat_max": -37.8030,
    "lon_min": 144.9450,
    "lon_max": 144.9800,
}

_SEARCH_LIMIT = 10


def _within_supported_area(latitude: float, longitude: float) -> bool:
    return (_CBD_BBOX["lat_min"] <= latitude <= _CBD_BBOX["lat_max"]
            and _CBD_BBOX["lon_min"] <= longitude <= _CBD_BBOX["lon_max"])


def _dsn() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Use the Supabase pooled connection "
            "string on port 6543, e.g.:\n"
            '  $env:DATABASE_URL = "postgresql://postgres.xxx:pw@'
            'aws-0-REGION.pooler.supabase.com:6543/postgres"'
        )
    return url


def _escape_like(text: str) -> str:
    """Escape ILIKE wildcards so a literal % or _ in a search doesn't act as one."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _search_sync(pattern: str, limit: int) -> list[dict]:
    # Synchronous psycopg, off the event loop via asyncio.to_thread — not
    # psycopg's native async mode, which requires a SelectorEventLoop and
    # breaks under Windows' default ProactorEventLoop (what uvicorn also
    # uses here). Matches the connection style already used in
    # data-pipeline/src/load.py.
    with psycopg.connect(_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT location_id, location_name, latitude, longitude
                FROM locations
                WHERE location_name ILIKE %s ESCAPE '\\'
                ORDER BY location_name
                LIMIT %s
                """,
                (pattern, limit),
            )
            return cur.fetchall()


def _nearest_sync(latitude: float, longitude: float) -> Optional[dict]:
    with psycopg.connect(_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT location_id, location_name
                FROM locations
                ORDER BY geom <->
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                LIMIT 1
                """,
                (longitude, latitude),
            )
            return cur.fetchone()


class PlaceService:
    def __init__(self, provider: Optional[GeocodingProvider] = None) -> None:
        self._provider = provider

    async def search(self, query: str) -> list[Place]:
        """Match query against known CBD sensor location names."""
        pattern = f"%{_escape_like(query)}%"
        rows = await asyncio.to_thread(_search_sync, pattern, _SEARCH_LIMIT)

        return [
            Place(
                id=str(row["location_id"]),
                name=row["location_name"],
                # No geocoded street address exists for these sensor points;
                # this is a descriptive placeholder, not a real address.
                address=f"{row['location_name']}, Melbourne VIC 3000",
                latitude=row["latitude"],
                longitude=row["longitude"],
                withinSupportedArea=True,  # every stored location was CBD-filtered on load
            )
            for row in rows
        ]

    async def reverse_geocode(self, latitude: float, longitude: float) -> Place:
        """Describe the given coordinates using the nearest known location's name."""
        row = await asyncio.to_thread(_nearest_sync, latitude, longitude)

        if row is None:
            return Place(
                id="unknown",
                name="Unknown location",
                address="Location data unavailable",
                latitude=latitude,
                longitude=longitude,
                withinSupportedArea=_within_supported_area(latitude, longitude),
            )

        return Place(
            id=str(row["location_id"]),
            name=row["location_name"],
            address=f"Near {row['location_name']}, Melbourne VIC 3000",
            latitude=latitude,
            longitude=longitude,
            withinSupportedArea=_within_supported_area(latitude, longitude),
        )
