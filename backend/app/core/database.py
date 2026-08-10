"""Shared PostgreSQL connection and readiness helpers."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from app.core.config import get_settings
from app.core.exceptions import DatabaseUnavailableError


def database_url() -> str:
    url = get_settings().database_url
    if not url:
        raise DatabaseUnavailableError("DATABASE_URL is not configured.")
    return url


@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    """Open a short-lived pooled Supabase/PostgreSQL connection."""
    settings = get_settings()
    try:
        with psycopg.connect(
            database_url(),
            row_factory=dict_row,
            connect_timeout=settings.database_connect_timeout,
            # Supabase's transaction pooler cannot retain server-side prepared
            # statements between transactions.
            prepare_threshold=None,
        ) as connection:
            yield connection
    except DatabaseUnavailableError:
        raise
    except psycopg.Error as exc:
        raise DatabaseUnavailableError("The database connection is unavailable.") from exc


def check_database() -> None:
    """Verify connectivity and the pipeline tables required by the API."""
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT to_regclass('public.locations') IS NOT NULL AS has_locations,
                       to_regclass('public.sensory_score') IS NOT NULL AS has_scores,
                       to_regclass('public.journeys') IS NOT NULL AS has_journeys,
                       to_regclass('public.route_options') IS NOT NULL AS has_routes,
                       to_regclass('public.navigation_sessions') IS NOT NULL AS has_sessions
                """
            )
            result = cursor.fetchone()
            required = (
                "has_locations",
                "has_scores",
                "has_journeys",
                "has_routes",
                "has_sessions",
            )
            if not result or not all(result[key] for key in required):
                raise DatabaseUnavailableError(
                    "The database is connected but required pipeline tables are missing."
                )
