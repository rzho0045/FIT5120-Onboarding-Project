# Sensory Routes — Local Full-Stack Integration Environment

This branch combines the current Vue frontend and FastAPI backend in one checkout
for reliable local integration testing. It demonstrates the complete sensory-aware
walking journey without requiring a database, paid API credentials, or external
geocoding, routing, crowd, or sensory-data services.

The application is currently a **database-free integration prototype**, not a
production navigation service. Browser-to-backend communication is real HTTP; the
business data returned by the backend is deterministic mock data.

## 1. Current Status

The following end-to-end flow is implemented and verified:

```text
Search distinct Melbourne CBD places
        ↓
Choose crowd and route preferences
        ↓
POST a real route-planning request to FastAPI
        ↓
Compare three routes rendered from backend DTOs and GeoJSON
        ↓
Start an in-memory navigation session
        ↓
POST deterministic location updates
        ↓
Trigger a high-crowd condition through the backend
        ↓
Request and compare alternative routes
        ↓
Accept an alternative or keep the current route
        ↓
Continue or end navigation
```

### Implemented

- Vue 3 and Vite frontend.
- Vue Router four-page workflow.
- Pinia journey, route, and navigation state.
- Session Storage persistence for frontend state.
- Leaflet and OpenStreetMap rendering.
- FastAPI application with modular routers.
- Pydantic request and response validation.
- Shared success and error response envelopes.
- Configurable CORS for local development.
- Deterministic place search with distinct Melbourne CBD fixtures.
- Route-planning validation and three route options.
- Distinct backend GeoJSON rendered by the frontend map.
- Route DTO and navigation DTO conversion in the frontend service layer.
- Process-local navigation-session persistence.
- Deterministic location-based navigation progress.
- Deterministic crowd escalation for integration testing.
- Alternative-route comparison and decision endpoints.
- Route and session identifier validation.
- Backend contract tests, frontend unit tests, production build validation, and a
  real-browser full-stack smoke test.
- User-facing fallback messages for place-search and reverse-geocoding failures.

### Not implemented yet

- PostgreSQL or another persistent database.
- PostGIS spatial persistence or spatial queries.
- A real geocoding provider.
- A real pedestrian-routing provider.
- Real crowd, noise, construction, event, or sensory-condition sources.
- A calibrated sensory-scoring and route-ranking model.
- GPS map matching and route-deviation detection.
- Continuous browser location tracking with `watchPosition`.
- User accounts, authentication, or authorisation.
- Production deployment, monitoring, backups, or incident response.

## 2. Repository Layout

```text
.
├── README.md                 # This full-stack integration guide
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI HTTP routers
│   │   ├── clients/          # Future external-provider protocols
│   │   ├── core/             # Configuration, exceptions, error handling
│   │   ├── repositories/     # Storage protocols and in-memory navigation storage
│   │   ├── schemas/          # Canonical Pydantic API models
│   │   ├── services/         # Place, route, and navigation business behavior
│   │   └── main.py           # FastAPI composition root
│   ├── docs/                 # Backend API and architecture documentation
│   ├── tests/                # Backend contract and behavior tests
│   ├── .env.example          # Local backend environment template
│   ├── .python-version       # Required Python major/minor version
│   └── requirements.txt      # Runtime and test dependencies
└── frontend/
    ├── docs/                 # Shared API contract
    ├── public/               # Static browser assets
    ├── scripts/              # Real-browser smoke test
    ├── src/
    │   ├── components/       # Shared UI, journey input, and Leaflet map
    │   ├── mocks/            # Optional frontend-only development fixtures
    │   ├── plugins/          # Pinia Session Storage persistence
    │   ├── router/           # Four-page route configuration
    │   ├── services/         # HTTP client and backend-to-view-model conversion
    │   ├── stores/           # Journey, routes, and navigation state
    │   ├── views/            # Plan, results, navigation, alternative-route pages
    │   └── main.js           # Vue application entry point
    ├── .env.example          # Real local API integration template
    ├── package.json          # Frontend commands and dependencies
    └── vite.config.js        # Vite and Vitest configuration
```

## 3. Architecture

### Frontend request path

```text
Vue View or Component
        ↓
Pinia Store
        ↓
Feature Service
        ↓
Shared API Client
        ↓
FastAPI HTTP Endpoint
```

Views do not call `fetch` directly. The service layer converts backend DTOs into
display-friendly frontend models. Examples include converting metres into kilometre
labels, converting lowercase enums into UI labels, and preserving backend GeoJSON
for Leaflet.

### Backend request path

```text
FastAPI Router
        ↓
Pydantic Request Validation
        ↓
Application Service
        ↓
Repository or Provider Boundary
        ↓
Pydantic Response Schema
        ↓
Shared Success Envelope
```

HTTP routers handle transport concerns only. Services contain deterministic business
rules. Repository protocols isolate persistence, and client protocols isolate future
third-party integrations.

### Error path

```text
Invalid request or domain rule
        ↓
Pydantic validation error or ApplicationError
        ↓
Central FastAPI exception handler
        ↓
{ "error": { "code", "message", "details" } }
        ↓
Frontend ApiError and user-facing feedback
```

## 4. What Is Real and What Is Mock

### Real integration behavior

- Browser requests cross the network boundary using `fetch`.
- CORS preflight and response headers are enforced by the browser.
- FastAPI validates query strings, JSON bodies, coordinates, enums, and identifiers.
- Success and error envelopes are serialized by Pydantic/FastAPI.
- The frontend maps backend DTOs into view models.
- Leaflet renders GeoJSON returned by the backend.
- Navigation sessions persist across requests within one server process.
- Route decisions update the backend session before the frontend changes screens.
- Automated tests launch a real headless Chrome browser.

### Deterministic mock behavior

- Place data is a small in-code Melbourne CBD fixture set.
- Reverse geocoding echoes coordinates with a mock label.
- Routes are generated from endpoints and offset midpoints, not a street network.
- Travel metrics, sensory load, and crowd exposure are predefined.
- Route conditions are derived from deterministic route fixtures.
- Location updates advance a fixed step and reduce fixed time/distance.
- The second location update produces high crowd and sensory load.
- Navigation sessions are stored in a Python dictionary.

This separation is intentional: deterministic mocks make integration reliable while
preserving interfaces that real infrastructure can implement later.

## 5. Requirements

- macOS, Linux, or Windows development environment.
- Python 3.11.x.
- Node.js 20 or later.
- npm.
- Google Chrome at the configured path for the supplied E2E script.

The current macOS development environment uses Homebrew Python at:

```text
/opt/homebrew/bin/python3.11
```

## 6. Initial Setup

Clone the repository and check out this branch:

```bash
git clone https://github.com/rzho0045/FIT5120-Onboarding-Project.git
cd FIT5120-Onboarding-Project
git switch test
```

### Backend setup

```bash
cd backend
/opt/homebrew/bin/python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On systems where `python3` already resolves to Python 3.11, this is also valid:

```bash
python3 -m venv .venv
```

### Frontend setup

```bash
cd ../frontend
npm ci
cp .env.example .env.local
```

Local environment files, virtual environments, dependencies, caches, and build
outputs are ignored by Git and must not be committed.

## 7. Environment Configuration

### Backend

`backend/.env.example`:

```env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

The comma-separated value permits the two common Vite hostnames. Production must
replace these with the deployed frontend origin and must not use a wildcard when
credentials or authenticated requests are introduced.

### Frontend

`frontend/.env.example`:

```env
VITE_USE_MOCK_API=false
VITE_API_BASE_URL=http://127.0.0.1:8000/api
VITE_MAP_TILE_URL=https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png
```

`VITE_USE_MOCK_API=false` is important: it proves the frontend uses FastAPI rather
than returning records from `frontend/src/mocks`.

## 8. Run the Application

Open two terminals.

### Terminal 1 — backend

```bash
cd backend
source .venv/bin/activate
python -m uvicorn --env-file .env app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend URLs:

- API root: `http://127.0.0.1:8000/api`
- Health: `http://127.0.0.1:8000/api/health`
- OpenAPI UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

### Terminal 2 — frontend

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

Open:

```text
http://127.0.0.1:5173/plan
```

## 9. Current Place Fixtures

The database-free backend currently supports deterministic search across:

| ID | Name | Address |
|---|---|---|
| `flinders` | Flinders Street Station | Flinders St, Melbourne VIC 3000 |
| `library` | State Library Victoria | 328 Swanston St, Melbourne VIC 3000 |
| `central` | Melbourne Central | Cnr La Trobe & Swanston St, Melbourne VIC 3000 |
| `fed-square` | Federation Square | Swanston St, Melbourne VIC 3000 |

Search is case-insensitive and matches both name and address. An unmatched query
returns an empty array. These fixtures are not a product limitation; they are a
stable replacement for a geocoding provider during integration development.

## 10. Current Route Fixtures

Every valid route-plan request returns three comparable options:

| Route | Duration | Distance | Sensory Load | Crowd Exposure |
|---|---:|---:|---|---|
| Calmest Route | 24 min | 1800 m | Low | Low |
| Balanced Route | 20 min | 1600 m | Moderate | Moderate |
| Fastest Route | 18 min | 1500 m | High | High |

Each route uses the selected origin and destination plus a distinct midpoint. The
result is valid demonstration GeoJSON but not a legal pedestrian street path.

## 11. Navigation Simulation

Navigation is deterministic so tests can reproduce the same outcome:

1. `POST /navigation/start` validates the selected route and creates an active
   in-memory session.
2. The first `POST /navigation/{id}/location` advances the current step and reduces
   remaining time and distance.
3. The second location update changes crowd and sensory load to `high`.
4. The frontend requests `GET /navigation/{id}/alternative-route`.
5. Accepting an alternative validates the route ID and resets route-specific
   instructions, time, distance, and conditions.
6. Ending navigation persists `status=ended` in process memory.

This is not GPS map matching. Fixed progress exists only to exercise the complete
navigation contract without live location infrastructure.

## 12. API Summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Process liveness |
| GET | `/api/places/search?query=...` | Filter supported place fixtures |
| GET | `/api/places/reverse-geocode` | Exercise coordinate-to-place flow |
| POST | `/api/routes/plan` | Return three candidate routes |
| GET | `/api/routes/{routeId}/conditions` | Return route sensory conditions |
| POST | `/api/navigation/start` | Start an in-memory session |
| GET | `/api/navigation/{sessionId}` | Read the current session |
| POST | `/api/navigation/{sessionId}/location` | Advance deterministic progress |
| GET | `/api/navigation/{sessionId}/alternative-route` | Compare alternatives |
| POST | `/api/navigation/{sessionId}/accept-alternative` | Switch active route |
| POST | `/api/navigation/{sessionId}/keep-current` | Validate keep-current decision |
| POST | `/api/navigation/{sessionId}/end` | End the session |

The canonical field-level contract is documented in:

- `backend/docs/api-contract.md`
- `frontend/docs/api-contract.md`

## 13. Testing

### Backend tests

```bash
cd backend
source .venv/bin/activate
python -m pytest -q
```

Current coverage includes:

- Success-envelope health response.
- Place search fields, filtering, empty results, and validation errors.
- Reverse-geocoding response shape.
- Route fields, enums, GeoJSON coordinate order, and distinct geometry.
- Same-origin/destination rejection.
- Route-condition lookup and unknown-route errors.
- Navigation start, read, location progress, alternatives, decisions, and end state.
- Missing-session and invalid-route error envelopes.

### Frontend tests

```bash
cd frontend
npm test
```

Current coverage includes:

- Journey request payload creation.
- Independent mock route results.
- Backend route DTO conversion and GeoJSON preservation.

### Production build

```bash
cd frontend
npm run build
```

### Real-browser full-stack smoke test

Start both servers first, then run:

```bash
cd frontend
npm run test:e2e
```

The script uses Chrome to search places, plan a route, start navigation, submit
location updates, request an alternative, accept it, and return to navigation. It
also collects browser console and page errors.

## 14. Current Verification Baseline

At the time of this README update:

```text
Backend tests:          10 passed
Frontend test files:    2 passed
Frontend tests:         3 passed
Frontend production:    build passed
Full-stack E2E:         passed
Browser errors:         none
Final E2E route:        /navigation
```

A third-party Starlette TestClient deprecation warning is currently present. It does
not fail tests, but dependency compatibility should be resolved and pinned before a
production release.

## 15. Known Limitations

### Persistence

- Navigation sessions exist only in one Python process.
- Restarting Uvicorn deletes all sessions.
- Multiple workers would not share session state.
- Journeys and routes are regenerated rather than persisted.

### Data quality

- Place coverage is limited to deterministic fixtures.
- Route geometry is not based on walkable streets.
- Duration and distance are predefined.
- Sensory and crowd values are predefined.
- No source timestamp or confidence model exists for sensory inputs.

### Navigation accuracy

- Browser location is not continuously watched.
- Coordinates are validated but not map-matched.
- Progress uses fixed increments.
- Route deviation and arrival are not calculated from geometry.
- Crowd escalation is deterministic rather than data-driven.

### Product readiness

- No authentication or user ownership model exists.
- No production secrets or provider configuration exists.
- No rate limiting, metrics, tracing, or alerting exists.
- No backup, restore, retention, or privacy workflow exists.

## 16. Next Work — Recommended Order

### Phase A — Database foundation

1. Select PostgreSQL with PostGIS if spatial querying is required.
2. Add database configuration and secret management.
3. Add SQLAlchemy (or the selected data layer) and Alembic migrations.
4. Create tables for places, journeys, routes, route steps, navigation sessions,
   route decisions, sensory zones, and condition observations.
5. Implement `JourneyRepository`, `RouteRepository`, and a persistent
   `NavigationRepository`.
6. Add repository integration tests against a dedicated test database.
7. Define backup, restore, retention, and deletion behavior.

Suggested core relationships:

```text
Journey 1 ── * Route 1 ── * RouteStep
Journey 1 ── * NavigationSession
NavigationSession 1 ── * RouteDecision
SensoryZone 1 ── * ConditionObservation
```

### Phase B — Real place search

1. Select and approve a geocoding provider.
2. Implement the `GeocodingProvider` protocol.
3. Add timeouts, retries, quota handling, and provider error mapping.
4. Restrict or label results according to the supported service area.
5. Cache appropriate place results if provider terms permit it.
6. Move deterministic place records into test fixtures.

### Phase C — Real walking routes

1. Select a pedestrian-routing provider or routing engine.
2. Implement the `RoutingProvider` protocol.
3. Convert provider geometry and steps into canonical route schemas.
4. Validate route geometry and walkability.
5. Persist generated journeys and routes.
6. Move deterministic route generation into test fixtures.

### Phase D — Sensory and crowd model

1. Confirm authoritative data sources for crowd, noise, traffic, construction,
   events, transport hubs, and other sensory factors.
2. Define freshness, confidence, and unavailable/stale behavior.
3. Match route segments to sensory zones and time-based conditions.
4. Normalise inputs into explainable segment-level scores.
5. Aggregate segment scores into route-level sensory load and crowd exposure.
6. Apply user-priority weights and produce recommendation explanations.
7. Validate the model with domain stakeholders and user research.

### Phase E — Real navigation

1. Use `navigator.geolocation.watchPosition` with explicit permission handling.
2. Define update frequency, accuracy thresholds, and battery considerations.
3. Implement map matching against the selected route.
4. Calculate current step, remaining geometry, time, and distance.
5. Detect deviation, arrival, and expired sessions.
6. Evaluate upcoming route conditions and trigger real crowd alerts.
7. Recalculate alternatives from the user's current matched position.
8. Replace deterministic location progress with production navigation logic.

### Phase F — Production readiness

1. Add authentication and authorisation if user accounts are in scope.
2. Apply API rate limiting and secure CORS configuration.
3. Protect provider and database secrets outside the repository.
4. Define precise-location consent, retention, deletion, and logging rules.
5. Add structured logs, metrics, traces, error monitoring, and alerts.
6. Add CI for backend tests, frontend tests, builds, migrations, and E2E.
7. Create staging and production deployment environments.
8. Perform accessibility, security, performance, recovery, and browser testing.

## 17. Mock Retirement Strategy

Mocks should not be deleted all at once. Replace one production path only after its
real implementation is tested and integrated:

```text
Implement real provider/repository
        ↓
Add unit and integration tests
        ↓
Connect the frontend or service consumer
        ↓
Verify failure and fallback behavior
        ↓
Remove the mock from the production path
        ↓
Keep deterministic data under tests/fixtures or tests/mocks
```

Recommended retirement order:

1. Replace in-memory repositories after database migrations and repository tests.
2. Replace place fixtures after geocoding integration.
3. Replace route fixtures after pedestrian routing integration.
4. Replace fixed sensory classifications after a validated sensory model exists.
5. Replace deterministic location progress after map matching is complete.
6. Keep deterministic fixtures permanently for automated tests and offline demos.

## 18. Branch Responsibility

- `frontend`: source of truth for production frontend development.
- `backend`: source of truth for production backend development.
- `test`: combined integration environment and full-stack validation.

Integration fixes should be reviewed and moved back to their owning branch rather
than living only in `test`. The `test` branch should be refreshed regularly from the
approved frontend and backend states.

## 19. Definition of Done for the Database-Free Integration Stage

This stage is considered complete when:

- A new developer can follow this README and start both applications.
- The frontend runs with `VITE_USE_MOCK_API=false`.
- Place search returns distinct origin and destination records.
- Route planning returns valid, distinct GeoJSON.
- The frontend displays backend route metrics and geometry.
- Navigation starts with both journey and route IDs.
- Location updates change backend session state.
- An alternative route can be requested and accepted.
- Ending navigation persists the ended state within the process.
- Backend tests, frontend tests, frontend build, and E2E all pass.
- Browser console and page errors are empty during the complete flow.

These conditions are currently satisfied. The next major stage is persistent data
and real provider integration, not additional client-side simulation.
