"""Shared API envelopes, enums, and health schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel


class CrowdLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class SensoryLoad(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class RoutePriority(str, Enum):
    LOWEST_SENSORY_LOAD = "lowest-sensory-load"
    BALANCED = "balanced"
    SHORTEST_TIME = "shortest-time"


class SensoryDataStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    STALE = "stale"


class NavigationStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ENDED = "ended"
    EXPIRED = "expired"


class ErrorCode(str, Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    OUTSIDE_SUPPORTED_AREA = "OUTSIDE_SUPPORTED_AREA"
    SENSORY_DATA_UNAVAILABLE = "SENSORY_DATA_UNAVAILABLE"
    NO_LOW_CROWD_ROUTE = "NO_LOW_CROWD_ROUTE"
    NO_ROUTE_FOUND = "NO_ROUTE_FOUND"
    NAVIGATION_SESSION_EXPIRED = "NAVIGATION_SESSION_EXPIRED"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    INTERNAL_ERROR = "INTERNAL_ERROR"


DataT = TypeVar("DataT")


class SuccessResponse(BaseModel, Generic[DataT]):
    """The success envelope required by api-contract.md."""

    data: DataT


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    """The error envelope required by api-contract.md."""

    error: ErrorBody


class HealthStatus(BaseModel):
    status: str = "ok"


class DatabaseHealthStatus(BaseModel):
    status: str = "ok"
    database: str = "connected"
