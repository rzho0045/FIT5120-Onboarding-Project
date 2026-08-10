# UrbanEase — sensory-friendly Melbourne walking routes

UrbanEase is a deployable demonstration application that helps users compare
walking routes using crowd and sensory conditions around Melbourne CBD. It
combines a Vue 3 frontend, FastAPI backend, PostgreSQL/PostGIS database, and a
repeatable City of Melbourne data pipeline.

## Implemented user flow

1. Search real locations loaded by the data pipeline.
2. Select origin, destination, crowd preference, and route priority.
3. Compare three distinct walking paths, travel estimates, and database-backed
   crowd/sensory ratings on a Leaflet map.
4. Start a persisted navigation session.
5. Submit browser or simulated location updates and refresh nearby conditions.
6. Compare, accept, or reject an alternative route.
7. Continue or end navigation.

An OpenRouteService key enables provider-generated pedestrian geometry and
instructions. Without a key, the application remains fully demonstrable using
three deterministic path alternatives; their distance is calculated from the
geometry and their sensory ratings still come from PostgreSQL/PostGIS.

## Architecture

```text
Vue / Pinia / Leaflet
        |
        | JSON over /api
        v
FastAPI services and repositories
        |
        +---- OpenRouteService (optional)
        |
        v
PostgreSQL 15+ / PostGIS
        ^
        |
clean -> transform -> forecast -> load
        City of Melbourne datasets
```

Route plans, route DTOs, and navigation sessions are persisted in PostgreSQL.
The frontend keeps a session-storage copy only for browser refresh continuity.

## Repository layout

```text
backend/       FastAPI API, services, repositories, schemas, and tests
frontend/      Vue application, unit tests, and browser smoke test
data/          ignored raw/interim/processed pipeline artifacts
src/           canonical pipeline stages
sql/           idempotent PostgreSQL/PostGIS schema
scripts/       setup checks
render.yaml    frontend and backend deployment Blueprint
docs/          deployment instructions
```

The canonical data pipeline uses the root `config.py`, `src/`, and `sql/` files.

## Local setup

Requirements: Python 3.11, Node.js 20+, PostgreSQL 15+ with PostGIS, and Chrome
for the supplied browser smoke test.

Create a database, then set its URL in the current shell:

```bash
export DATABASE_URL=postgresql:///fit5120_onboarding
```

Install and load the pipeline:

```bash
python3.11 -m venv .pipeline-venv
.pipeline-venv/bin/pip install -r requirements.txt
.pipeline-venv/bin/python src/clean.py
.pipeline-venv/bin/python src/transform.py
.pipeline-venv/bin/python src/forecast.py
.pipeline-venv/bin/python src/load.py --schema
.pipeline-venv/bin/python src/load.py --verify
```

Processed files already present locally can be loaded directly with the final
two commands. Loading is idempotent.

Set up and start the backend:

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set `DATABASE_URL` in `backend/.env` or inherit it from the shell. Secrets must
never be committed.

In a second terminal, start the frontend:

```bash
cd frontend
npm ci
cp .env.example .env
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/plan`.

## Verification

```bash
backend/.venv/bin/python -m pytest -q
cd frontend && npm test && npm run build
```

With both local servers running and real API mode enabled:

```bash
cd frontend && npm run test:e2e
```

Useful readiness endpoints:

- `GET http://127.0.0.1:8000/api/health` — process liveness
- `GET http://127.0.0.1:8000/api/health/database` — database and schema readiness
- `GET http://127.0.0.1:8000/docs` — interactive OpenAPI documentation

## Deployment

See [docs/deployment.md](docs/deployment.md). Railway configuration is checked
in for both services. The intended hosted database is Supabase
PostgreSQL/PostGIS.

## Demonstration scope

This version intentionally omits accounts, permanent user-location history,
payments, operational monitoring, and production high availability. Those are
not required for the complete demonstration flow. Live conditions are based on
the latest imported public dataset snapshot, not a guaranteed real-time safety
service.
