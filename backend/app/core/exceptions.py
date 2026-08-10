"""Stable application exceptions mapped to the API error envelope."""

from __future__ import annotations

from typing import Any, Optional

from app.schemas.common import ErrorCode


class ApplicationError(Exception):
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
    def __init__(self, session_id: str) -> None:
        super().__init__(
            ErrorCode.NAVIGATION_SESSION_EXPIRED,
            "The navigation session has expired or does not exist.",
            status_code=404,
            details={"sessionId": session_id},
        )


class DatabaseUnavailableError(ApplicationError):
    def __init__(self, message: str) -> None:
        super().__init__(
            ErrorCode.SENSORY_DATA_UNAVAILABLE,
            message,
            status_code=503,
        )
