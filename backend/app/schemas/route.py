"""Schemas for route planning and route conditions."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import CrowdLevel, RoutePriority, SensoryDataStatus, SensoryLoad


class RouteLocation(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RoutePlanRequest(BaseModel):
    origin: RouteLocation
    destination: RouteLocation
    preferredCrowdLevel: CrowdLevel
    routePriority: RoutePriority


class RouteStep(BaseModel):
    id: str
    instruction: str
    distanceMetres: int = Field(ge=0)
    streetName: str
    maneuver: str


class GeoJSONLineString(BaseModel):
    """GeoJSON line coordinates are always [longitude, latitude]."""

    type: Literal["LineString"] = "LineString"
    coordinates: list[tuple[float, float]] = Field(min_length=2)


class RouteOption(BaseModel):
    id: str
    name: str
    durationMinutes: int = Field(ge=0)
    distanceMetres: int = Field(ge=0)
    sensoryLoad: SensoryLoad
    crowdExposure: CrowdLevel
    recommended: bool
    summary: str
    geometry: GeoJSONLineString
    steps: list[RouteStep]


class RoutePlanData(BaseModel):
    journeyId: str
    generatedAt: datetime
    sensoryDataStatus: SensoryDataStatus
    routes: list[RouteOption]


class RouteConditions(BaseModel):
    routeId: str
    sensoryLoad: SensoryLoad
    crowdLevel: CrowdLevel
    updatedAt: datetime
    dataStatus: SensoryDataStatus
