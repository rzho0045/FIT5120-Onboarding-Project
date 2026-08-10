<!-- Project overview and Phase 1 setup guide for the Sensory Routes backend. -->
# FIT5120-Onboarding-Project

## Sensory Routes Backend

FastAPI foundation for the Sensory Routes walking-navigation API. This is a small demonstration backend with contract-compatible schemas, shared envelopes, CORS, health checks, and mock endpoint responses.

## Phase 1 scope

- Contract-compatible `/api` endpoint registration.
- Pydantic schemas for places, routes, navigation, success responses, and errors.
- Required service, client, and repository files.
- Static mock data and process-local navigation sessions for tests.
- Contract tests for health, endpoints, GeoJSON coordinate order, and error envelopes.

The endpoints use mock data. They do not call external APIs or a database.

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

Copy `.env.example` to `.env` and set `CORS_ORIGINS` to the frontend's local address when needed.

## Phase 1 mocks and interfaces

`PlaceService`, `RoutingService`, and `NavigationService` return deterministic mock responses. Navigation sessions are stored in memory only so the navigation endpoints can be demonstrated in one local server process.
