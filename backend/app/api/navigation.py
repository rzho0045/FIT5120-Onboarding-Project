"""HTTP adapters for the complete in-memory navigation-session workflow.

The module creates one repository and service for the process. Consequently,
sessions survive across requests in a local run but disappear when the server
restarts. This deliberately mirrors the future database-backed workflow while
remaining self-contained for integration testing.
"""

from fastapi import APIRouter, Response, status

from app.repositories.navigation_repository import InMemoryNavigationRepository
from app.schemas.common import SuccessResponse
from app.schemas.navigation import (
    AcceptAlternativeRequest,
    AlternativeRouteData,
    EndNavigationData,
    LocationUpdateRequest,
    NavigationSession,
    NavigationStartRequest,
)
from app.services.navigation_service import NavigationService

router = APIRouter(prefix="/navigation", tags=["navigation"])
_navigation_service = NavigationService(InMemoryNavigationRepository())
# Keeping a single repository instance is essential: constructing a repository per
# request would erase every session before the next navigation call arrived.


@router.post("/start", response_model=SuccessResponse[NavigationSession])
async def start_navigation(
    request: NavigationStartRequest,
) -> SuccessResponse[NavigationSession]:
    """Create an active navigation session from a journey and selected route."""
    return SuccessResponse(data=await _navigation_service.start(request))


@router.get("/{session_id}", response_model=SuccessResponse[NavigationSession])
async def get_navigation(session_id: str) -> SuccessResponse[NavigationSession]:
    """Read the latest persisted in-process state for a navigation session."""
    return SuccessResponse(data=await _navigation_service.get(session_id))


@router.post("/{session_id}/location", response_model=SuccessResponse[NavigationSession])
async def update_location(
    session_id: str, payload: LocationUpdateRequest
) -> SuccessResponse[NavigationSession]:
    """Apply one location update and return deterministic navigation progress."""
    return SuccessResponse(
        data=await _navigation_service.record_location(session_id, payload)
    )


@router.get(
    "/{session_id}/alternative-route",
    response_model=SuccessResponse[AlternativeRouteData],
)
async def get_alternative_route(
    session_id: str,
) -> SuccessResponse[AlternativeRouteData]:
    """Compare the active route with deterministic lower-exposure alternatives."""
    return SuccessResponse(data=await _navigation_service.get_alternative(session_id))


@router.post(
    "/{session_id}/accept-alternative", response_model=SuccessResponse[NavigationSession]
)
async def accept_alternative(
    session_id: str, request: AcceptAlternativeRequest
) -> SuccessResponse[NavigationSession]:
    """Switch the active session to a validated alternative route."""
    return SuccessResponse(
        data=await _navigation_service.accept_alternative(session_id, request.routeId)
    )


@router.post("/{session_id}/keep-current", status_code=status.HTTP_204_NO_CONTENT)
async def keep_current(session_id: str) -> Response:
    """Record a valid keep-current decision without changing route state."""
    await _navigation_service.keep_current(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/end", response_model=SuccessResponse[EndNavigationData])
async def end_navigation(session_id: str) -> SuccessResponse[EndNavigationData]:
    """Mark a session as ended and return the decision timestamp."""
    return SuccessResponse(data=await _navigation_service.end(session_id))
