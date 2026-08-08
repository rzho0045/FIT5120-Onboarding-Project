"""Schemas for navigation-session endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import CrowdLevel, NavigationStatus, SensoryLoad
from app.schemas.route import RouteOption


class NavigationStartRequest(BaseModel):
    journeyId: str = Field(min_length=1)
    routeId: str = Field(min_length=1)


class NavigationSession(BaseModel):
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
    updatedAt: datetime
    status: NavigationStatus = NavigationStatus.ACTIVE


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracyMetres: float = Field(gt=0)
    recordedAt: datetime


class CrowdAlert(BaseModel):
    """Phase 1 placeholder for the contract's optional crowdAlert."""

    message: str
    crowdLevel: CrowdLevel


class LocationUpdateData(NavigationSession):
    crowdAlert: Optional[CrowdAlert] = None


class AlternativeRouteData(BaseModel):
    current: RouteOption
    alternative: RouteOption
    lowestExposure: RouteOption
    reason: str


class AcceptAlternativeRequest(BaseModel):
    routeId: str = Field(min_length=1)


class EndNavigationData(BaseModel):
    id: str
    status: NavigationStatus
    endedAt: datetime
