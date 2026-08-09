"""Load immutable application configuration from environment variables.

The integration branch deliberately avoids a heavy settings dependency. A frozen
dataclass is sufficient for the current CORS setting, while the cached factory
ensures the environment is parsed only once per process. Database URLs, provider
credentials, and production flags can be added to ``Settings`` later.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _split_csv(value: str) -> list[str]:
    """Convert a comma-separated environment value into clean non-empty items."""
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Strongly typed runtime settings used while composing the application."""
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    """Read and cache settings for the lifetime of the Python process.

    Tests that change environment variables should call ``get_settings.cache_clear``
    before rebuilding the application; normal application code should never mutate
    the returned settings object.
    """
    return Settings(
        cors_origins=_split_csv(os.getenv("CORS_ORIGINS", "http://localhost:5173")),
    )
