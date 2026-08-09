"""Expose a lightweight process-health endpoint for local and hosted checks."""

from fastapi import APIRouter

from app.schemas.common import HealthStatus, SuccessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=SuccessResponse[HealthStatus])
async def health_check() -> SuccessResponse[HealthStatus]:
    """Confirm that the FastAPI process can receive and serialize a request."""
    return SuccessResponse(data=HealthStatus())
