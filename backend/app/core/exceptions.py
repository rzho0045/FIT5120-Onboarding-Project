"""Domain exceptions that can cross service boundaries safely.

Services raise these exceptions when a request is syntactically valid but cannot
be fulfilled according to application rules. The HTTP layer converts them into the
canonical ``{"error": ...}`` response without leaking internal stack traces.
"""

from __future__ import annotations

from typing import Any, Optional

from app.schemas.common import ErrorCode


class ApplicationError(Exception):
    """Base exception carrying a public error code and HTTP response metadata."""
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        status_code: int = 400,
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class NavigationSessionExpiredError(ApplicationError):
    """Report a missing or expired navigation session using a stable API code."""
    def __init__(self, session_id: str) -> None:
        super().__init__(
            ErrorCode.NAVIGATION_SESSION_EXPIRED,
            "The navigation session has expired or does not exist.",
            status_code=404,
            details={"sessionId": session_id},
        )
