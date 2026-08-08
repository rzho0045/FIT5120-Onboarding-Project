"""Environment-backed application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    """Load the frontend origin allowed by the local CORS configuration."""
    return Settings(
        cors_origins=_split_csv(os.getenv("CORS_ORIGINS", "http://localhost:5173")),
    )
