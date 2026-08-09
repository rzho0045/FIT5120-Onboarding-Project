<!-- Brief, code-based overview of the current Phase 1 backend. -->
# Backend Overview

## Current Backend Structure

```text
backend/
|-- app/
|   |-- __init__.py
|   |-- main.py
|   |-- api/
|   |   |-- __init__.py
|   |   |-- health.py
|   |   |-- navigation.py
|   |   |-- places.py
|   |   `-- routes.py
|   |-- clients/
|   |   |-- __init__.py
|   |   |-- geocoding_client.py
|   |   `-- routing_client.py
|   |-- core/
|   |   |-- __init__.py
|   |   |-- config.py
|   |   |-- error_handlers.py
|   |   `-- exceptions.py
|   |-- repositories/
|   |   |-- __init__.py
|   |   |-- journey_repository.py
|   |   |-- navigation_repository.py
|   |   `-- route_repository.py
|   |-- schemas/
|   |   |-- __init__.py
|   |   |-- common.py
|   |   |-- navigation.py
|   |   |-- place.py
|   |   `-- route.py
|   `-- services/
|       |-- __init__.py
|       |-- navigation_service.py
|       |-- place_service.py
|       `-- routing_service.py
|-- docs/
|   |-- api-contract.md
|   `-- backend-overview.md
|-- tests/
|   |-- __init__.py
|   |-- test_health.py
|   |-- test_navigation.py
|   |-- test_places.py
|   `-- test_routes.py
|-- .env.example
|-- .gitignore
|-- .python-version
|-- README.md
`-- requirements.txt
```

## Folder Responsibilities

- `api/`: FastAPI route definitions for health, places, routes, and navigation.
- `schemas/`: Pydantic request, response, enum, and response-envelope models.
- `services/`: Current mock behaviour used by the API routes.
- `clients/`: Interface-only geocoding and routing provider protocols; no provider is implemented or called.
- `repositories/`: Repository protocols plus the in-memory navigation-session implementation.
- `core/`: CORS configuration and API error-envelope handling.
- `tests/`: FastAPI contract tests for the registered endpoints and error responses.
- `docs/`: The API contract and this current-state overview.

All `__init__.py` files only identify Python packages and contain no application behaviour.

## Important Files

- `app/main.py`: Creates the FastAPI application, applies CORS, registers error handlers, and registers all `/api` routers.
- `app/api/*.py`: Exposes the current HTTP endpoints and passes requests to services.
- `app/schemas/common.py`: Defines the shared success and error envelopes and contract enums.
- `app/schemas/place.py`, `route.py`, and `navigation.py`: Define the endpoint request and response shapes.
- `app/services/place_service.py` and `routing_service.py`: Return static mock places, routes, and route conditions.
- `app/services/navigation_service.py`: Creates and reads mock navigation sessions and returns static navigation data.
- `app/repositories/navigation_repository.py`: Contains the active in-memory session store. `journey_repository.py` and `route_repository.py` are interface-only.
- `app/clients/geocoding_client.py` and `routing_client.py`: Interface-only provider protocols.
- `app/core/error_handlers.py`: Converts validation and application errors to the contract error envelope.
- `.env.example`: Provides the local `CORS_ORIGINS` setting.
- `requirements.txt`: Lists FastAPI, Uvicorn, pytest, and httpx.

## Current Dependency Flow

```text
HTTP request
  -> api/ route module
  -> service
  -> mock response
  -> shared schema and { "data": ... } envelope
```

Navigation uses the only active repository implementation:

```text
navigation API route
  -> NavigationService
  -> InMemoryNavigationRepository
  -> process-local session dictionary
```

`PlaceService` and `RoutingService` do not call `clients/`. The provider protocols in `clients/` are not used at runtime. The journey and route repository protocols are also not used at runtime.

## Current Status

Completed:

- The FastAPI application registers the health, place, route, and navigation endpoints under `/api`.
- Success responses use `{ "data": ... }`; validation and application errors use the documented error envelope.
- Request and response schemas follow the current API contract, including contract enums and GeoJSON longitude-latitude coordinate order.
- Basic CORS configuration reads `CORS_ORIGINS`.
- Eight pytest contract tests cover health, place, route, navigation, and validation-error responses.

Mock, placeholder, or not implemented:

- Place search and reverse geocoding return static mock data.
- Route planning, route conditions, and alternative routes return static mock data.
- Navigation does not perform location matching or route calculation; location updates only refresh the in-memory session timestamp.
- Geocoding and routing clients are protocol definitions only.
- Journey and route repositories are protocol definitions only.
- No external API calls or database connection exists in the current code.
