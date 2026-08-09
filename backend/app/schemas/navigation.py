"""Validated requests and responses for the navigation-session lifecycle.

Navigation uses camelCase fields because these models implement the existing API
contract consumed by the Vue application. A future internal domain model may use
Python-style names and map to these transport schemas at the API boundary.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import CrowdLevel, NavigationStatus, SensoryLoad
from app.schemas.route import RouteOption


class NavigationStartRequest(BaseModel):
    """Identify the planned journey and selected route used to start navigation."""
    journeyId: str = Field(min_length=1)
    routeId: str = Field(min_length=1)


class NavigationSession(BaseModel):
    """Snapshot of all state required to render the live-navigation screen."""
    id: str
    selectedRouteId: str
    instruction: str
    nextInstruction: Optional[str]
    remainingMinutes: int = Field(ge=0)
    remainingDistanceMetres: int = Field(ge=0)
    sensoryLoad: SensoryLoad
    crowdLevel: CrowdLevel
    currentStreet: str
    currentStepIndex: int = Field(ge=0)
    status: NavigationStatus = NavigationStatus.ACTIVE
    updatedAt: datetime


class LocationUpdateRequest(BaseModel):
    """Timestamped browser-geolocation sample supplied by the frontend."""
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracyMetres: float = Field(gt=0)
    recordedAt: datetime


class AlternativeRouteData(BaseModel):
    """Comparable current, alternative, and lowest-exposure route options."""
    current: RouteOption
    alternative: RouteOption
    lowestExposure: RouteOption
    reason: str


class AcceptAlternativeRequest(BaseModel):
    """Identify the proposed route the user has explicitly accepted."""
    routeId: str = Field(min_length=1)


class EndNavigationData(BaseModel):
    """Confirmation returned after a session is marked as ended."""
    id: str
    status: NavigationStatus
    endedAt: datetime
