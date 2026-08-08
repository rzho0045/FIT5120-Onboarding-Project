"""Infrastructure health endpoint."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.common import HealthStatus, SuccessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=SuccessResponse[HealthStatus])
async def health_check() -> SuccessResponse[HealthStatus]:
    settings = get_settings()
    return SuccessResponse(data=HealthStatus(status="ok", environment=settings.environment))
