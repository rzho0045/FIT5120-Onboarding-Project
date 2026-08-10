"""Database fakes keep contract tests deterministic and offline."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest


@pytest.fixture(autouse=True)
def fake_database_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import routes
    from app.services import place_service, routing_service

    # Contract tests must stay deterministic even when a developer's ignored
    # backend/.env contains a real routing-provider key.
    monkeypatch.setattr(routes._routing_service, "_provider", None)

    monkeypatch.setattr(
        place_service,
        "_search_sync",
        lambda pattern, limit: [
            {
                "location_id": 1,
                "location_name": "Flinders Street Station",
                "latitude": -37.8183,
                "longitude": 144.9671,
            }
        ],
    )
    monkeypatch.setattr(
        place_service,
        "_nearest_sync",
        lambda latitude, longitude: {
            "location_id": 1,
            "location_name": "Flinders Street Station",
        },
    )
    reading = {
        "crowd_index": 0.25,
        "composite_score": 0.30,
        "valid_from": datetime.now(timezone.utc),
    }
    monkeypatch.setattr(
        routing_service,
        "_nearest_reading_sync",
        lambda latitude, longitude: reading,
    )
    monkeypatch.setattr(routing_service, "_route_reading_sync", lambda route: reading)
    monkeypatch.setattr(routing_service, "_stored_route_sync", lambda route_id: None)
    monkeypatch.setattr(routing_service, "_latest_reading_sync", lambda: reading)
