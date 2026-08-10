"""Contract skeleton for route-planning endpoints."""

from fastapi import APIRouter

from app.schemas.common import SuccessResponse
from app.schemas.route import RouteConditions, RoutePlanData, RoutePlanRequest
from app.services.routing_service import RoutingService

router = APIRouter(prefix="/routes", tags=["routes"])
_routing_service = RoutingService()


@router.post("/plan", response_model=SuccessResponse[RoutePlanData])
async def plan_route(request: RoutePlanRequest) -> SuccessResponse[RoutePlanData]:
    return SuccessResponse(data=await _routing_service.plan(request))


@router.get("/{route_id}/conditions", response_model=SuccessResponse[RouteConditions])
async def get_route_conditions(route_id: str) -> SuccessResponse[RouteConditions]:
    return SuccessResponse(data=await _routing_service.get_conditions(route_id))
