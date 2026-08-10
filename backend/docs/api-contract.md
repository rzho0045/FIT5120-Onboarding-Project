<!-- Canonical API contract copy used by the backend implementation. -->
# Sensory Routes API Contract

Base path: `/api`  
Content type: `application/json`  
Coordinates use GeoJSON order: `[longitude, latitude]`. Dates use ISO 8601.

## Response envelope

Successful responses return `{ "data": ... }`. Errors use:

```json
{ "error": { "code": "NO_ROUTE_FOUND", "message": "No walking route was found.", "details": null } }
```

Supported error codes: `VALIDATION_ERROR`, `OUTSIDE_SUPPORTED_AREA`,
`SENSORY_DATA_UNAVAILABLE`, `NO_LOW_CROWD_ROUTE`, `NO_ROUTE_FOUND`,
`NAVIGATION_SESSION_EXPIRED`, `REQUEST_TIMEOUT`, `INTERNAL_ERROR`.

## Places

### `GET /places/search?query={text}`

Returns an array of places:

```json
{ "data": [{ "id": "flinders", "name": "Flinders Street Station", "address": "Flinders St, Melbourne VIC 3000", "latitude": -37.8183, "longitude": 144.9671, "withinSupportedArea": true }] }
```

### `GET /places/reverse-geocode?lat={latitude}&lng={longitude}`

Returns one place in the same format.

## Route planning

### `POST /routes/plan`

Request:

```json
{ "origin": { "name": "Flinders Street Station", "latitude": -37.8183, "longitude": 144.9671 }, "destination": { "name": "State Library Victoria", "latitude": -37.8098, "longitude": 144.9652 }, "preferredCrowdLevel": "low", "routePriority": "lowest-sensory-load" }
```

Response:

```json
{
  "data": {
    "journeyId": "journey-123",
    "generatedAt": "2026-08-06T10:30:00+10:00",
    "sensoryDataStatus": "available",
    "routes": [{
      "id": "calmest", "name": "Calmest Route", "durationMinutes": 24,
      "distanceMetres": 1800, "sensoryLoad": "low", "crowdExposure": "low",
      "recommended": true, "summary": "Avoids 2 high-density areas",
      "geometry": { "type": "LineString", "coordinates": [[144.9671, -37.8183], [144.9652, -37.8098]] },
      "steps": [{ "id": "step-1", "instruction": "Continue straight", "distanceMetres": 250, "streetName": "Flinders Street", "maneuver": "straight" }]
    }]
  }
}
```

### `GET /routes/{routeId}/conditions`

Returns `{ "data": { "routeId": "calmest", "sensoryLoad": "low", "crowdLevel": "low", "updatedAt": "...", "dataStatus": "available" } }`.

## Navigation

### `POST /navigation/start`

Request: `{ "journeyId": "journey-123", "routeId": "calmest" }`.

Response contains `id`, `selectedRouteId`, `instruction`, `nextInstruction`,
`remainingMinutes`, `remainingDistanceMetres`, `sensoryLoad`, `crowdLevel`,
`currentStreet`, `currentStepIndex`, and `updatedAt`.

### `GET /navigation/{sessionId}`

Returns the current navigation session in the same format.

### `POST /navigation/{sessionId}/location`

Request: `{ "latitude": -37.815, "longitude": 144.966, "accuracyMetres": 12, "recordedAt": "..." }`.
Returns the updated session and may include `crowdAlert`.

### `GET /navigation/{sessionId}/alternative-route`

Returns `{ "data": { "current": {...}, "alternative": {...}, "lowestExposure": {...}, "reason": "crowd_above_preference" } }`.

### `POST /navigation/{sessionId}/accept-alternative`

Request: `{ "routeId": "alternative-1" }`. Returns the updated session.

### `POST /navigation/{sessionId}/keep-current`

Records the decision and returns HTTP 204.

### `POST /navigation/{sessionId}/end`

Returns `{ "data": { "id": "session-123", "status": "ended", "endedAt": "..." } }`.

## Enumerations

- Crowd and sensory load: `low | moderate | high`
- Route priority: `lowest-sensory-load | balanced | shortest-time`
- Sensory data status: `available | unavailable | stale`
- Navigation status: `active | completed | ended | expired`
