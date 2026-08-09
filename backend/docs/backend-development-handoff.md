<!-- English handoff for the next backend implementation stage. -->
# Sensory Routes Backend Development Handoff

## Purpose

This document assigns the next backend work after the database-free integration
prototype. It is based on the current `test` branch. The current frontend already
calls the FastAPI API over HTTP, but the backend returns deterministic fixtures and
stores navigation sessions only in process memory.

The goal of the next stage is to replace those fixture-backed paths in small,
testable steps without changing the public API contract unless the team explicitly
agrees to a contract change.

## Current Working System

The following flow already works locally:

```text
Vue frontend
  -> FastAPI /api endpoints
  -> deterministic services
  -> in-memory navigation session
  -> contract-compatible JSON responses
```

The API paths, camelCase field names, lower-case enum values, ISO 8601 timestamps,
metres, minutes, and GeoJSON `[longitude, latitude]` coordinate order are defined
in `backend/docs/api-contract.md`. Keep these external rules stable.

## Files and Responsibilities

| Path | Current role | Next-stage responsibility |
|---|---|---|
| `app/main.py` | Creates FastAPI, CORS, handlers, and routers. | Wire configuration and concrete repository/provider dependencies here or through dependency factories. |
| `app/api/` | Thin HTTP routers for places, routes, navigation, and health. | Keep routers thin. Do not put provider, SQL, scoring, or map-matching logic here. |
| `app/schemas/` | Canonical Pydantic API request and response models. | Preserve contract fields. Add fields only after frontend agreement and contract documentation updates. |
| `app/services/place_service.py` | Returns four fixed place fixtures. | Use a geocoding provider and supported-area validation. |
| `app/services/routing_service.py` | Builds three fixed demonstration routes. | Obtain walking candidates, apply sensory data, rank routes, and persist results. |
| `app/services/navigation_service.py` | Advances progress by fixed increments and stores sessions in memory. | Process real location updates, use persisted sessions, and calculate state transitions. |
| `app/clients/geocoding_client.py` | Protocol only. | Add a provider adapter that implements `GeocodingProvider`. |
| `app/clients/routing_client.py` | Protocol only. | Add a provider adapter that implements `RoutingProvider`. |
| `app/repositories/journey_repository.py` | Protocol only. | Implement saved journey retrieval and storage. |
| `app/repositories/route_repository.py` | Protocol only. | Implement generated-route and route-step storage/retrieval. |
| `app/repositories/navigation_repository.py` | Protocol plus in-memory session dictionary. | Add a persistent implementation and retain the in-memory class for tests/offline demos. |
| `app/core/config.py` | Reads only `CORS_ORIGINS`. | Add database and provider configuration without putting secrets in Git. |
| `app/core/error_handlers.py` | Creates contract error envelopes. | Map provider, data, and persistence failures to existing error codes. |
| `tests/` | Endpoint and deterministic workflow tests. | Add service, repository, provider-failure, and integration tests as each real path is introduced. |

## Data Needed by the Frontend

The frontend does not need a separate "search algorithm dataset." It needs API
results from the backend. A geocoding service can supply place search; a walking
routing service can supply route candidates; the backend combines those routes with
sensory-condition data and returns the existing DTOs.

| Data category | Minimum information needed | Backend use |
|---|---|---|
| Supported-area definition | An agreed Melbourne CBD boundary, preferably a polygon or another precise rule. | Reject or label places and journeys outside the service area using `OUTSIDE_SUPPORTED_AREA`. |
| Place/geocoding data | Place ID, name, address, latitude, longitude, and provider/source metadata. | Power `/places/search` and `/places/reverse-geocode`. |
| Walking-route data | Candidate geometry, distance in metres, duration in minutes, ordered steps, street names, and manoeuvres. | Power `/routes/plan`, route display, and navigation instructions. |
| Sensory and crowd conditions | Spatial area or segment reference, crowd/noise/traffic/construction/event indicators, source, observation time, expiry time, and quality/status. | Produce route sensory load, crowd exposure, condition refreshes, and alternative-route decisions. |
| Route-to-condition relationship | A way to associate route geometry or segments with condition areas. | Aggregate conditions along each candidate route. |

If a routing provider already supplies walking geometry and steps, the project does
not need to collect a separate road-network dataset. If the team later operates its
own routing engine, a routable road-network dataset becomes necessary; that is a
separate infrastructure decision.

## Backend Developer Tasks

### 1. Persistence Foundation

Work with the database owner before writing repository code.

- Add database configuration through environment variables; never commit real URLs
  or passwords.
- Implement the existing journey, route, and navigation repository protocols.
- Persist a generated journey, its routes and steps, active navigation sessions,
  and route decisions needed by the current API.
- Replace the runtime use of `InMemoryNavigationRepository` only after persistent
  repository tests pass.
- Ensure `POST /navigation/start` verifies that the requested journey and route
  exist and are related. The current fixture implementation does not validate the
  submitted journey ID.
- Keep the in-memory implementation available for unit tests and offline demos.

### 2. Real Place Search and Reverse Geocoding

- Implement an adapter for the protocol in `app/clients/geocoding_client.py` after
  the team selects a provider and confirms its usage terms.
- Inject the adapter into `PlaceService`; do not call a provider directly from an
  API router.
- Apply the agreed supported-area rule to both search and reverse-geocoding results.
- Map unavailable, timed-out, or malformed provider responses to the contract error
  envelope. Do not expose provider credentials or raw internal exceptions.
- Move the current four deterministic places into test fixtures when the live path
  is ready.

### 3. Real Walking Routes and Route Persistence

- Implement a `RoutingProvider` adapter in `app/clients/routing_client.py` after a
  provider or routing engine has been selected.
- Convert provider output into the existing `RouteOption`, `RouteStep`, and
  `GeoJSONLineString` schemas.
- Preserve metres, minutes, ISO timestamps, and GeoJSON longitude-first order.
- Persist the journey and generated candidate routes through the repository layer.
- Replace fixed route metrics and midpoint geometry in `RoutingService` only after
  contract tests cover the new mapping.

### 4. Sensory and Route-Condition Logic

- Agree with the data-cleaning team on normalised condition fields and quality
  rules before implementing a score.
- Divide or associate route geometry with condition areas/segments.
- Aggregate the latest valid conditions into route sensory load and crowd exposure.
- Rank alternatives according to `preferredCrowdLevel` and `routePriority`.
- Return `unavailable` or `stale` data status honestly when inputs cannot support a
  reliable result; use existing contract error codes where appropriate.
- Replace fixed results from `get_conditions` with data-backed values.

### 5. Navigation and Alternative Routes

- Persist the selected route, session status, current step, and latest usable
  location according to the agreed privacy rules.
- Validate timestamp ordering and coordinate accuracy before processing a location
  update.
- Map-match locations to the selected geometry, calculate remaining distance/time,
  advance steps, and identify deviation or arrival.
- Define an explicit `crowdAlert` response field only if the frontend and API
  contract are updated together. The current contract says it may exist, but the
  current schema does not include it.
- Generate alternative routes from the current matched position to the original
  destination, rather than returning fixed routes from a fixture.
- Enforce valid session transitions: an ended or completed session must not accept
  new location updates or route decisions. Record keep-current and accept decisions
  when persistent storage is available.

## Collaboration with the Data-Cleaning Team

The backend developer should not guess how raw data is interpreted. Before coding
the sensory model, agree on a small written data contract with the data team.

Request these deliverables from the data-cleaning team:

- A data dictionary with every field name, unit, allowed values, source, and update
  frequency.
- WGS84 coordinates for points and GeoJSON `[longitude, latitude]` for geometries.
- A clear spatial identifier or geometry for each condition area.
- Normalised crowd/noise/traffic/construction/event values and the rule used to
  convert raw observations into those values.
- `observedAt`, `expiresAt`, source, and data-quality/status fields for every
  time-sensitive condition record.
- Documented handling for duplicates, missing values, invalid coordinates,
  out-of-area records, and stale observations.
- A small deterministic sample dataset for backend tests and a repeatable import
  format for the database team.

The backend developer should provide the data team with:

- The required API enums: `low`, `moderate`, `high`, and `available`,
  `unavailable`, `stale`.
- The exact units: metres for distance and minutes for duration.
- The supported-area boundary rule once confirmed.
- Example route geometry and the required route-condition fields.

Do not let raw CSV column names leak into public API schemas. Convert cleaned data
inside the repository/service layer.

## Collaboration with the Database Team

The database team owns database setup, migrations, access control, backup choices,
and the physical schema. The backend developer owns the repository implementation
and API-facing domain mapping.

Agree on the following before implementation:

- A local development connection method, a separate test database, and environment
  variable names for connection configuration.
- Which team owns each migration and how migrations are reviewed and applied.
- Stable primary keys and the relationships needed for journeys, routes, steps,
  navigation sessions, decisions, and condition records.
- Geometry storage and spatial-query conventions if PostGIS is selected.
- Seed/import workflow for the cleaned sample data.
- A test reset strategy so repository tests do not depend on leftover data.
- Privacy rules for precise navigation locations, including whether they are stored,
  for how long, and who may access them.

The backend developer should then map the database records to the existing Pydantic
schemas. Internal table names and columns may differ from API names; the public API
must remain contract-compatible.

## Integration Rules

1. Keep API paths and existing public fields stable unless the frontend developer
   agrees and `api-contract.md` is updated in the same change.
2. Keep external-provider code inside `app/clients/`, persistence code inside
   `app/repositories/`, and business rules inside `app/services/`.
3. Add tests with fake provider responses before enabling a live provider in the
   local integration environment.
4. Add repository integration tests only after the database team provides a
   repeatable test setup.
5. Move approved changes from the owning `backend` branch into `test` for
   full-stack verification; do not treat `test` as the sole source of backend code.
6. Run backend tests, frontend tests, the frontend build, and the full-stack smoke
   test after each integrated change.

## Recommended Delivery Order

1. Confirm the supported area and the database/data-team contracts.
2. Implement and test persistence repositories.
3. Implement real place search and reverse geocoding.
4. Implement walking-route retrieval, canonical DTO mapping, and route persistence.
5. Integrate cleaned sensory-condition data and route-condition calculation.
6. Replace deterministic navigation progress with real location processing.
7. Implement current-position alternative routing and durable decisions.

Authentication, production monitoring, rate limiting, and production deployment are
important later concerns, but they are not prerequisites for replacing the current
database-free demonstration data with a working local MVP.
