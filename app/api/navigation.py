"""Contract skeleton for navigation-session endpoints."""

from fastapi import APIRouter, Response, status

from app.repositories.navigation_repository import InMemoryNavigationRepository
from app.schemas.common import SuccessResponse
from app.schemas.navigation import (
    AcceptAlternativeRequest,
    AlternativeRouteData,
    EndNavigationData,
    LocationUpdateData,
    LocationUpdateRequest,
    NavigationSession,
    NavigationStartRequest,
)
from app.services.navigation_service import NavigationService

router = APIRouter(prefix="/navigation", tags=["navigation"])
_navigation_service = NavigationService(InMemoryNavigationRepository())


@router.post("/start", response_model=SuccessResponse[NavigationSession])
async def start_navigation(
    request: NavigationStartRequest,
) -> SuccessResponse[NavigationSession]:
    return SuccessResponse(data=await _navigation_service.start(request))


@router.get("/{session_id}", response_model=SuccessResponse[NavigationSession])
async def get_navigation(session_id: str) -> SuccessResponse[NavigationSession]:
    return SuccessResponse(data=await _navigation_service.get(session_id))


@router.post("/{session_id}/location", response_model=SuccessResponse[LocationUpdateData])
async def update_location(
    session_id: str, payload: LocationUpdateRequest
) -> SuccessResponse[LocationUpdateData]:
    # Location map matching is intentionally deferred beyond Phase 1.
    _ = payload
    return SuccessResponse(data=await _navigation_service.record_location(session_id))


@router.get(
    "/{session_id}/alternative-route",
    response_model=SuccessResponse[AlternativeRouteData],
)
async def get_alternative_route(
    session_id: str,
) -> SuccessResponse[AlternativeRouteData]:
    return SuccessResponse(data=await _navigation_service.get_alternative(session_id))


@router.post(
    "/{session_id}/accept-alternative", response_model=SuccessResponse[NavigationSession]
)
async def accept_alternative(
    session_id: str, request: AcceptAlternativeRequest
) -> SuccessResponse[NavigationSession]:
    return SuccessResponse(
        data=await _navigation_service.accept_alternative(session_id, request.routeId)
    )


@router.post("/{session_id}/keep-current", status_code=status.HTTP_204_NO_CONTENT)
async def keep_current(session_id: str) -> Response:
    await _navigation_service.keep_current(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/end", response_model=SuccessResponse[EndNavigationData])
async def end_navigation(session_id: str) -> SuccessResponse[EndNavigationData]:
    return SuccessResponse(data=await _navigation_service.end(session_id))
