"""Environment-backed application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent

# Prefer backend/.env for service-specific settings, then allow the root .env
# used by the data pipeline to provide the shared DATABASE_URL.
load_dotenv(BACKEND_ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env")


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    cors_origins: list[str]
    database_url: str | None
    database_connect_timeout: int
    openrouteservice_api_key: str | None
    openrouteservice_base_url: str


@lru_cache
def get_settings() -> Settings:
    """Load runtime configuration from the environment or backend/.env."""
    return Settings(
        cors_origins=_split_csv(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            )
        ),
        database_url=os.getenv("DATABASE_URL"),
        database_connect_timeout=int(os.getenv("DATABASE_CONNECT_TIMEOUT", "10")),
        openrouteservice_api_key=os.getenv("OPENROUTESERVICE_API_KEY"),
        openrouteservice_base_url=os.getenv(
            "OPENROUTESERVICE_BASE_URL", "https://api.openrouteservice.org"
        ).rstrip("/"),
    )
