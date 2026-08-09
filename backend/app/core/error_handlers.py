"""Translate backend exceptions into the canonical JSON error envelope.

Every frontend-facing error has the same top-level shape. This lets the frontend
API client handle validation, domain, timeout, and server errors consistently.
Unexpected exceptions are logged server-side but intentionally return a generic
message so implementation details are not exposed to clients.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import ApplicationError
from app.schemas.common import ErrorBody, ErrorCode, ErrorResponse

logger = logging.getLogger(__name__)


def _error_response(
    *,
    status_code: int,
    code: ErrorCode,
    message: str,
    details: Optional[object] = None,
) -> JSONResponse:
    """Serialize one validated error body into a FastAPI JSON response."""
    payload = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def register_error_handlers(app: FastAPI) -> None:
    """Attach domain, validation, and final-fallback handlers to ``app``."""

    # Domain errors are already safe to expose because services choose their
    # public message, error code, status, and optional diagnostic details.
    @app.exception_handler(ApplicationError)
    async def handle_application_error(_: Request, exc: ApplicationError) -> JSONResponse:
        return _error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic/FastAPI validation errors include field locations and reasons.
        # Returning them under ``details`` helps the frontend and API tests identify
        # invalid input without changing the stable human-readable message.
        return _error_response(
            status_code=422,
            code=ErrorCode.VALIDATION_ERROR,
            message="Request validation failed.",
            details=exc.errors(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        # This is the last safety net. Log the original exception for operators,
        # but never return its text or traceback to the browser.
        logger.exception("Unhandled application error", exc_info=exc)
        return _error_response(
            status_code=500,
            code=ErrorCode.INTERNAL_ERROR,
            message="An unexpected error occurred.",
        )
