"""HTTP adapters for route planning and condition refresh operations.

The router owns request/response serialization only. Deterministic route creation,
same-location validation, and route lookup remain in ``RoutingService`` so the same
rules can be reused by tests or future non-HTTP callers.
"""

from fastapi import APIRouter

from app.schemas.common import SuccessResponse
from app.schemas.route import RouteConditions, RoutePlanData, RoutePlanRequest
from app.services.routing_service import RoutingService

router = APIRouter(prefix="/routes", tags=["routes"])
_routing_service = RoutingService()


@router.post("/plan", response_model=SuccessResponse[RoutePlanData])
async def plan_route(request: RoutePlanRequest) -> SuccessResponse[RoutePlanData]:
    """Plan three sensory-aware mock routes for a validated journey request."""
    return SuccessResponse(data=await _routing_service.plan(request))


@router.get("/{route_id}/conditions", response_model=SuccessResponse[RouteConditions])
async def get_route_conditions(route_id: str) -> SuccessResponse[RouteConditions]:
    """Return the deterministic condition classification for one known route."""
    return SuccessResponse(data=await _routing_service.get_conditions(route_id))
