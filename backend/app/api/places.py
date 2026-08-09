"""HTTP adapters for place search and reverse-geocoding operations.

FastAPI validates query-string ranges before the service is called. The service
currently searches deterministic Melbourne CBD fixtures; its public interface is
already compatible with a future geocoding provider.
"""

from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.common import SuccessResponse
from app.schemas.place import Place
from app.services.place_service import PlaceService

router = APIRouter(prefix="/places", tags=["places"])
_place_service = PlaceService()
# A process-wide stateless service is sufficient for the deterministic fixture
# implementation. Provider-backed deployments can replace this with dependency
# injection when credentials and lifecycle management are introduced.


@router.get("/search", response_model=SuccessResponse[list[Place]])
async def search_places(
    query: Annotated[str, Query(min_length=1, max_length=200)],
) -> SuccessResponse[list[Place]]:
    """Return supported places whose name or address contains ``query``."""
    return SuccessResponse(data=await _place_service.search(query))


@router.get("/reverse-geocode", response_model=SuccessResponse[Place])
async def reverse_geocode(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lng: Annotated[float, Query(ge=-180, le=180)],
) -> SuccessResponse[Place]:
    """Convert validated coordinates into the current mock place representation."""
    return SuccessResponse(data=await _place_service.reverse_geocode(lat, lng))
