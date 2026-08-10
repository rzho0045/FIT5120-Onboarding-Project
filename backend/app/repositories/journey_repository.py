"""Persistence boundary for route-planning journeys."""

from __future__ import annotations

import asyncio
from typing import Optional, Protocol

from psycopg.types.json import Jsonb

from app.core.database import connect
from app.schemas.route import RoutePlanData, RoutePlanRequest


class JourneyRepository(Protocol):
    async def save(self, request: RoutePlanRequest, result: RoutePlanData) -> None: ...

    async def get(self, journey_id: str) -> Optional[RoutePlanData]: ...


class PostgresJourneyRepository:
    async def save(self, request: RoutePlanRequest, result: RoutePlanData) -> None:
        await asyncio.to_thread(self._save, request, result)

    @staticmethod
    def _save(request: RoutePlanRequest, result: RoutePlanData) -> None:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO journeys
                    (journey_id, request_payload, generated_at, sensory_data_status)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (journey_id) DO UPDATE SET
                    request_payload = EXCLUDED.request_payload,
                    generated_at = EXCLUDED.generated_at,
                    sensory_data_status = EXCLUDED.sensory_data_status
                """,
                (
                    result.journeyId,
                    Jsonb(request.model_dump(mode="json")),
                    result.generatedAt,
                    result.sensoryDataStatus.value,
                ),
            )

    async def get(self, journey_id: str) -> Optional[RoutePlanData]:
        return await asyncio.to_thread(self._get, journey_id)

    @staticmethod
    def _get(journey_id: str) -> Optional[RoutePlanData]:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT journey_id, generated_at, sensory_data_status,
                       COALESCE(jsonb_agg(r.route_payload ORDER BY r.route_id)
                                FILTER (WHERE r.route_id IS NOT NULL), '[]') AS routes
                FROM journeys j
                LEFT JOIN route_options r USING (journey_id)
                WHERE journey_id = %s
                GROUP BY journey_id, generated_at, sensory_data_status
                """,
                (journey_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return RoutePlanData.model_validate(
            {
                "journeyId": row["journey_id"],
                "generatedAt": row["generated_at"],
                "sensoryDataStatus": row["sensory_data_status"],
                "routes": row["routes"],
            }
        )
