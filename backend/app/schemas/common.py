"""Shared API envelopes, stable enums, error codes, and health schemas.

String enums protect the contract from spelling/case drift while still serializing
to plain JSON strings understood by JavaScript. Generic success envelopes ensure
every successful endpoint returns its payload under the same ``data`` key.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel


class CrowdLevel(str, Enum):
    """Normalised crowd-exposure categories shared by routes and navigation."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class SensoryLoad(str, Enum):
    """Normalised overall sensory-load categories shown by the frontend."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class RoutePriority(str, Enum):
    """Supported user strategies for ranking candidate walking routes."""
    LOWEST_SENSORY_LOAD = "lowest-sensory-load"
    BALANCED = "balanced"
    SHORTEST_TIME = "shortest-time"


class SensoryDataStatus(str, Enum):
    """Freshness/availability state for sensory condition information."""
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    STALE = "stale"


class NavigationStatus(str, Enum):
    """Lifecycle states for an active or finished navigation session."""
    ACTIVE = "active"
    COMPLETED = "completed"
    ENDED = "ended"
    EXPIRED = "expired"


class ErrorCode(str, Enum):
    """Machine-readable failures that frontend code may handle explicitly."""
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
    """Public error information nested inside ``ErrorResponse``."""
    code: ErrorCode
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    """The error envelope required by api-contract.md."""

    error: ErrorBody


class HealthStatus(BaseModel):
    """Minimal liveness result returned by the health endpoint."""
    status: str = "ok"
