"""Validated route-planning requests, GeoJSON, route options, and conditions.

These models are the canonical boundary between backend route logic and frontend
DTO mapping. Distances remain numeric metres in the API; the frontend is responsible
for locale-aware display formatting. GeoJSON always follows longitude/latitude order.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import CrowdLevel, RoutePriority, SensoryDataStatus, SensoryLoad


class RouteLocation(BaseModel):
    """Origin or destination supplied by a selected place suggestion."""
    name: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RoutePlanRequest(BaseModel):
    """Complete user input required to rank candidate walking routes."""
    origin: RouteLocation
    destination: RouteLocation
    preferredCrowdLevel: CrowdLevel
    routePriority: RoutePriority


class RouteStep(BaseModel):
    """One ordered human-readable instruction along a route."""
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
    """One comparable route candidate with metrics, geometry, and instructions."""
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
    """Route-planning result grouped under a stable journey identifier."""
    journeyId: str
    generatedAt: datetime
    sensoryDataStatus: SensoryDataStatus
    routes: list[RouteOption]


class RouteConditions(BaseModel):
    """Latest sensory classification and freshness metadata for one route."""
    routeId: str
    sensoryLoad: SensoryLoad
    crowdLevel: CrowdLevel
    updatedAt: datetime
    dataStatus: SensoryDataStatus
