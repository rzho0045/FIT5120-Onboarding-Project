"""OpenRouteService pedestrian-routing integration."""

from __future__ import annotations

import math
from typing import Protocol

import httpx

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.schemas.common import CrowdLevel, ErrorCode, SensoryLoad
from app.schemas.route import RouteLocation, RouteOption
from app.schemas.route import GeoJSONLineString, RouteStep


class RoutingProvider(Protocol):
    """Implement this interface when an approved routing provider is selected."""

    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation
    ) -> list[RouteOption]: ...


class OpenRouteServiceProvider:
    """Fetch real walking geometry, distance, duration, and instructions."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        settings = get_settings()
        self._api_key = api_key
        self._base_url = base_url or settings.openrouteservice_base_url
        self._client = client

    async def get_walking_routes(
        self, origin: RouteLocation, destination: RouteLocation
    ) -> list[RouteOption]:
        payload = {
            "coordinates": [
                [origin.longitude, origin.latitude],
                [destination.longitude, destination.latitude],
            ],
            "instructions": True,
            "alternative_routes": {
                "target_count": 3,
                "share_factor": 0.8,
                "weight_factor": 1.6,
            },
        }
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(timeout=15)
        try:
            response = await client.post(
                f"{self._base_url}/v2/directions/foot-walking/geojson",
                headers={
                    "Authorization": self._api_key,
                    "Accept": "application/geo+json",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            features = response.json().get("features", [])
            if not features:
                raise ApplicationError(
                    ErrorCode.NO_ROUTE_FOUND,
                    "OpenRouteService did not return a walking route.",
                    status_code=404,
                )
            return [self._to_route(feature, index) for index, feature in enumerate(features)]
        except httpx.TimeoutException as exc:
            raise ApplicationError(
                ErrorCode.REQUEST_TIMEOUT,
                "The walking route request timed out.",
                status_code=504,
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "OpenRouteService could not calculate a walking route.",
                status_code=502,
                details={"providerStatus": exc.response.status_code},
            ) from exc
        except httpx.RequestError as exc:
            raise ApplicationError(
                ErrorCode.NO_ROUTE_FOUND,
                "The walking route provider is unavailable.",
                status_code=502,
            ) from exc
        finally:
            if owns_client:
                await client.aclose()

    @staticmethod
    def _to_route(feature: dict, index: int) -> RouteOption:
        properties = feature.get("properties", {})
        summary = properties.get("summary", {})
        segments = properties.get("segments", [])
        steps = [step for segment in segments for step in segment.get("steps", [])]
        route_ids = ("calmest", "balanced", "fastest")
        route_names = ("Walking Route 1", "Walking Route 2", "Walking Route 3")
        route_id = route_ids[index] if index < len(route_ids) else f"route-{index + 1}"
        route_name = route_names[index] if index < len(route_names) else f"Walking Route {index + 1}"
        return RouteOption(
            id=route_id,
            name=route_name,
            durationMinutes=max(1, math.ceil(float(summary.get("duration", 0)) / 60)),
            distanceMetres=max(0, round(float(summary.get("distance", 0)))),
            sensoryLoad=SensoryLoad.LOW,
            crowdExposure=CrowdLevel.LOW,
            recommended=index == 0,
            summary="Real walking route from OpenRouteService.",
            geometry=GeoJSONLineString.model_validate(feature.get("geometry")),
            steps=[
                RouteStep(
                    id=f"{route_id}-step-{step_index + 1}",
                    instruction=step.get("instruction", "Continue"),
                    distanceMetres=max(0, round(float(step.get("distance", 0)))),
                    streetName=step.get("name") or "Walking path",
                    maneuver=str(step.get("type", "continue")),
                )
                for step_index, step in enumerate(steps)
            ],
        )
