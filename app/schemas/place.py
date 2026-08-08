"""Schemas for place search and reverse geocoding."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Place(BaseModel):
    id: str
    name: str
    address: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    withinSupportedArea: bool
