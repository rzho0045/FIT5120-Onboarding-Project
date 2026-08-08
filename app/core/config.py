"""Environment-backed application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str
    environment: str
    api_prefix: str
    cors_origins: list[str]

    @property
    def is_debug(self) -> bool:
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    """Load Phase 1 settings without binding to a deployment provider."""
    return Settings(
        app_name=os.getenv("APP_NAME", "Sensory Routes API"),
        environment=os.getenv("APP_ENV", "development"),
        api_prefix=os.getenv("API_PREFIX", "/api"),
        cors_origins=_split_csv(os.getenv("CORS_ORIGINS", "http://localhost:5173")),
    )
