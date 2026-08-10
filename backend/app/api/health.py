"""Process liveness and database readiness endpoints."""

import asyncio

from fastapi import APIRouter

from app.core.database import check_database
from app.schemas.common import DatabaseHealthStatus, HealthStatus, SuccessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=SuccessResponse[HealthStatus])
async def health_check() -> SuccessResponse[HealthStatus]:
    return SuccessResponse(data=HealthStatus())


@router.get("/health/database", response_model=SuccessResponse[DatabaseHealthStatus])
async def database_health_check() -> SuccessResponse[DatabaseHealthStatus]:
    await asyncio.to_thread(check_database)
    return SuccessResponse(data=DatabaseHealthStatus())
