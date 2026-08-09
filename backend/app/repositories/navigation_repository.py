"""Persistence boundary and process-local implementation for navigation sessions.

The protocol describes storage behavior without selecting a database library. The
in-memory class makes the complete workflow testable now; a PostgreSQL implementation
can later satisfy the same methods and be injected into ``NavigationService``.
"""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.navigation import NavigationSession


class NavigationRepository(Protocol):
    """Minimum persistence operations required by the navigation service."""
    async def create(self, session: NavigationSession) -> NavigationSession: ...

    async def get(self, session_id: str) -> Optional[NavigationSession]: ...

    async def update(self, session: NavigationSession) -> NavigationSession: ...


class InMemoryNavigationRepository:
    """Store sessions in one Python process for local integration.

    Data disappears on restart and is not shared between workers. Those limitations
    are intentional and clearly separate this class from production persistence.
    """

    def __init__(self) -> None:
        # A dictionary gives deterministic O(1) lookup by public session ID.
        self._sessions: dict[str, NavigationSession] = {}

    async def create(self, session: NavigationSession) -> NavigationSession:
        """Insert a new session and return the stored snapshot."""
        self._sessions[session.id] = session
        return session

    async def get(self, session_id: str) -> Optional[NavigationSession]:
        """Return a session snapshot, or ``None`` when the ID is unknown."""
        return self._sessions.get(session_id)

    async def update(self, session: NavigationSession) -> NavigationSession:
        """Replace the complete stored snapshot for an existing session ID."""
        self._sessions[session.id] = session
        return session
