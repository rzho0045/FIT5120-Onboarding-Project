"""Infrastructure health endpoint."""

from fastapi import APIRouter

from app.schemas.common import HealthStatus, SuccessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=SuccessResponse[HealthStatus])
async def health_check() -> SuccessResponse[HealthStatus]:
    return SuccessResponse(data=HealthStatus())
