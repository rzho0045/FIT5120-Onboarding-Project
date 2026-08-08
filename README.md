<!-- Project overview and Phase 1 setup guide for the Sensory Routes backend. -->
# FIT5120-Onboarding-Project

## Sensory Routes Backend

FastAPI foundation for the Sensory Routes walking-navigation API. This is Phase 1 only: it establishes the backend structure, contract-compatible schemas, shared envelopes, validation, CORS, health checks, error handling, and replaceable boundaries for later work.

## Phase 1 scope

- Contract-compatible `/api` endpoint registration.
- Pydantic schemas for places, routes, navigation, success responses, and errors.
- Service, client, and repository boundaries.
- Static mock data and one process-local navigation-session repository for tests.
- Contract tests for health, endpoints, GeoJSON coordinate order, and error envelopes.

Not implemented: provider integrations, map matching, route or sensory scoring, crowd data, AI or ML, PostgreSQL/PostGIS, migrations, database schema, and deployment.

## Install and run

Python 3.11.x is required for this project. The repository includes a
`.python-version` file so version managers can select the shared runtime.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn --env-file .env app.main:app --reload
```

The API is available at `http://127.0.0.1:8000/api`; OpenAPI documentation is at `http://127.0.0.1:8000/docs`.

## Test

```bash
cd backend
pytest
```

## Configuration

Copy `.env.example` to `.env` and set `APP_NAME`, `APP_ENV`, `API_PREFIX`, and `CORS_ORIGINS` as needed. Phase 1 reads environment variables directly and does not require database or provider credentials.

## Phase 1 mocks and interfaces

`PlaceService` and `RoutingService` return deterministic mock responses. `NavigationService` only stores sessions in memory and does not process positions or calculate routes. `GeocodingProvider`, `RoutingProvider`, and repository protocols are intentionally unimplemented boundaries for future phases.

## Unresolved contract points

- `crowdAlert` has no field-level shape in the contract; Phase 1 reserves a minimal placeholder schema and always returns `null`.
- Navigation-session responses list required fields but do not explicitly state whether `status` is included. Phase 1 returns the documented fields plus additive `status` for session lifecycle clarity.
- The Work Plan requests affected areas and preference-satisfaction data for route conditions, but these fields are absent from `api-contract.md`; they are not added in Phase 1.
- The Work Plan expects persistent journeys/routes/sessions later. Phase 1 uses in-memory sessions only and does not establish database persistence.
