"""Navigation-session repository interface and Phase 1 in-memory stub."""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.navigation import NavigationSession


class NavigationRepository(Protocol):
    async def create(self, session: NavigationSession) -> NavigationSession: ...

    async def get(self, session_id: str) -> Optional[NavigationSession]: ...

    async def update(self, session: NavigationSession) -> NavigationSession: ...


class InMemoryNavigationRepository:
    """Process-local storage used only to exercise the Phase 1 contract."""

    def __init__(self) -> None:
        self._sessions: dict[str, NavigationSession] = {}

    async def create(self, session: NavigationSession) -> NavigationSession:
        self._sessions[session.id] = session
        return session

    async def get(self, session_id: str) -> Optional[NavigationSession]:
        return self._sessions.get(session_id)

    async def update(self, session: NavigationSession) -> NavigationSession:
        self._sessions[session.id] = session
        return session
