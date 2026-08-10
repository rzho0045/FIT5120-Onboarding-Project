"""Persistence boundary for generated route options."""

from __future__ import annotations

import asyncio
from typing import Optional, Protocol

from psycopg.types.json import Jsonb

from app.core.database import connect
from app.schemas.route import RouteOption


class RouteRepository(Protocol):
    async def save_many(self, journey_id: str, routes: list[RouteOption]) -> None: ...

    async def get_by_id(self, journey_id: str, route_id: str) -> Optional[RouteOption]: ...

    async def list_by_journey(self, journey_id: str) -> list[RouteOption]: ...


class PostgresRouteRepository:
    async def save_many(self, journey_id: str, routes: list[RouteOption]) -> None:
        await asyncio.to_thread(self._save_many, journey_id, routes)

    @staticmethod
    def _save_many(journey_id: str, routes: list[RouteOption]) -> None:
        with connect() as connection, connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO route_options (journey_id, route_id, route_payload)
                VALUES (%s, %s, %s)
                ON CONFLICT (journey_id, route_id) DO UPDATE SET
                    route_payload = EXCLUDED.route_payload
                """,
                [
                    (journey_id, route.id, Jsonb(route.model_dump(mode="json")))
                    for route in routes
                ],
            )

    async def get_by_id(self, journey_id: str, route_id: str) -> Optional[RouteOption]:
        return await asyncio.to_thread(self._get_by_id, journey_id, route_id)

    @staticmethod
    def _get_by_id(journey_id: str, route_id: str) -> Optional[RouteOption]:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT route_payload FROM route_options
                WHERE journey_id = %s AND route_id = %s
                """,
                (journey_id, route_id),
            )
            row = cursor.fetchone()
        return RouteOption.model_validate(row["route_payload"]) if row else None

    async def list_by_journey(self, journey_id: str) -> list[RouteOption]:
        return await asyncio.to_thread(self._list_by_journey, journey_id)

    @staticmethod
    def _list_by_journey(journey_id: str) -> list[RouteOption]:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT route_payload FROM route_options
                WHERE journey_id = %s
                ORDER BY (route_payload->>'recommended')::boolean DESC,
                         (route_payload->>'durationMinutes')::integer
                """,
                (journey_id,),
            )
            rows = cursor.fetchall()
        return [RouteOption.model_validate(row["route_payload"]) for row in rows]
