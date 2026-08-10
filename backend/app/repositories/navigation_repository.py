"""Navigation-session persistence repositories."""

from __future__ import annotations

import asyncio
from typing import Optional, Protocol

from psycopg.types.json import Jsonb

from app.core.database import connect
from app.schemas.navigation import NavigationSession


class NavigationRepository(Protocol):
    async def create(
        self, journey_id: str, session: NavigationSession
    ) -> NavigationSession: ...

    async def get(self, session_id: str) -> Optional[NavigationSession]: ...

    async def update(self, session: NavigationSession) -> NavigationSession: ...

    async def delete(self, session_id: str) -> None: ...

    async def get_journey_id(self, session_id: str) -> Optional[str]: ...


class InMemoryNavigationRepository:
    """Process-local storage used only to exercise the Phase 1 contract."""

    def __init__(self) -> None:
        self._sessions: dict[str, NavigationSession] = {}
        self._journeys: dict[str, str] = {}

    async def create(
        self, journey_id: str, session: NavigationSession
    ) -> NavigationSession:
        self._sessions[session.id] = session
        self._journeys[session.id] = journey_id
        return session

    async def get(self, session_id: str) -> Optional[NavigationSession]:
        return self._sessions.get(session_id)

    async def update(self, session: NavigationSession) -> NavigationSession:
        self._sessions[session.id] = session
        return session

    async def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
        self._journeys.pop(session_id, None)

    async def get_journey_id(self, session_id: str) -> Optional[str]:
        return self._journeys.get(session_id)


class PostgresNavigationRepository:
    async def create(
        self, journey_id: str, session: NavigationSession
    ) -> NavigationSession:
        await asyncio.to_thread(self._upsert, journey_id, session)
        return session

    @staticmethod
    def _upsert(journey_id: str, session: NavigationSession) -> None:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO navigation_sessions
                    (session_id, journey_id, selected_route_id, session_payload,
                     status, updated_at)
                VALUES (%s, %s, %s, %s, 'active', %s)
                ON CONFLICT (session_id) DO UPDATE SET
                    selected_route_id = EXCLUDED.selected_route_id,
                    session_payload = EXCLUDED.session_payload,
                    status = 'active',
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    session.id,
                    journey_id,
                    session.selectedRouteId,
                    Jsonb(session.model_dump(mode="json")),
                    session.updatedAt,
                ),
            )

    async def get(self, session_id: str) -> Optional[NavigationSession]:
        return await asyncio.to_thread(self._get, session_id)

    @staticmethod
    def _get(session_id: str) -> Optional[NavigationSession]:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT session_payload FROM navigation_sessions
                WHERE session_id = %s AND status = 'active'
                """,
                (session_id,),
            )
            row = cursor.fetchone()
        return NavigationSession.model_validate(row["session_payload"]) if row else None

    async def update(self, session: NavigationSession) -> NavigationSession:
        await asyncio.to_thread(self._update, session)
        return session

    @staticmethod
    def _update(session: NavigationSession) -> None:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE navigation_sessions
                SET selected_route_id = %s, session_payload = %s, updated_at = %s
                WHERE session_id = %s AND status = 'active'
                """,
                (
                    session.selectedRouteId,
                    Jsonb(session.model_dump(mode="json")),
                    session.updatedAt,
                    session.id,
                ),
            )

    async def delete(self, session_id: str) -> None:
        await asyncio.to_thread(self._delete, session_id)

    @staticmethod
    def _delete(session_id: str) -> None:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE navigation_sessions
                SET status = 'ended', updated_at = NOW()
                WHERE session_id = %s
                """,
                (session_id,),
            )

    async def get_journey_id(self, session_id: str) -> Optional[str]:
        return await asyncio.to_thread(self._get_journey_id, session_id)

    @staticmethod
    def _get_journey_id(session_id: str) -> Optional[str]:
        with connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                "SELECT journey_id FROM navigation_sessions WHERE session_id = %s",
                (session_id,),
            )
            row = cursor.fetchone()
        return row["journey_id"] if row else None
