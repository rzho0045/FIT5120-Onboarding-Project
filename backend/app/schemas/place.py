"""Validated public representation of a searchable geographic place."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Place(BaseModel):
    """A named location with WGS84 coordinates and service-area eligibility."""
    id: str
    name: str
    address: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    withinSupportedArea: bool
