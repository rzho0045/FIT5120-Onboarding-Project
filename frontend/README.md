# Sensory Routes Frontend

Sensory Routes is a Vue 3 frontend prototype for sensory-aware walking navigation in Melbourne CBD. It helps users compare routes using travel time, distance, crowd exposure, and sensory load. During navigation, it can display changing crowd conditions and offer a calmer alternative route.

This document describes the actual implementation status, architecture, file responsibilities, page flow, state management, map integration, location features, API boundary, testing approach, backend handoff, and remaining work.

## 1. Implementation Status

### Completed

- Vue 3 and Vite application structure.
- Four responsive, single-column application views.
- Client-side navigation with Vue Router.
- Cross-page state management with Pinia.
- Session Storage persistence for Pinia state.
- Mock data and asynchronous service boundaries.
- Configurable mock API and real API modes.
- Debounced place suggestions.
- Browser Geolocation integration.
- Mock and real reverse-geocoding service paths.
- Leaflet maps with OpenStreetMap tiles.
- Route lines, origin, destination, user position, and high-density areas.
- Route selection, route details, crowd alerts, and rerouting confirmation.
- Loading, feedback, error, empty, and exception UI states.
- A documented backend API contract.
- Initial unit tests.
- A real Chrome four-page smoke test.
- Successful production builds.

### Remaining Before Production Readiness

The project is a complete interactive frontend prototype, but it is not yet a production-ready frontend.

1. Route Results states are still exposed through prototype controls instead of being fully derived from API response status and error codes.
2. Alternative Route standard and exception states are still exposed through prototype controls.
3. The following navigation operations are documented but not yet implemented in `navigationService.js`:
   - Sending user location updates.
   - Accepting an alternative route.
   - Keeping the current route.
   - Ending a navigation session through the backend.
4. Live navigation does not yet use polling, WebSockets, or Server-Sent Events.
5. Map route geometry is still defined by frontend mock coordinates rather than backend GeoJSON.
6. Place suggestions come from mock records unless real API mode is enabled and a backend place service exists.
7. Route Results and Live Navigation retain hidden legacy SVG map markup behind `v-if="false"`. It is not rendered, but should be removed during final cleanup.
8. Some unused Vite starter files remain in the repository.
9. Unit-test coverage is currently limited.
10. Real-backend integration testing, authentication, deployment, and production monitoring are not implemented.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Vue 3 | Components and views using Composition API and `<script setup>` |
| Vite | Development server and production builds |
| Vue Router | Client-side routing between the four views |
| Pinia | Journey, route, and navigation state |
| Leaflet | Interactive maps and route layers |
| OpenStreetMap | Default map tiles |
| Vitest | Unit testing |
| Vue Test Utils | Vue component testing infrastructure |
| jsdom | Browser-like unit-test environment |
| Playwright Core | Real Chrome smoke testing |

## 3. Installation

Requirements:

- Node.js 20 or later.
- npm.
- Google Chrome for the E2E smoke test.

Install dependencies:

```bash
npm install
```

Create the local environment file:

```bash
cp .env.example .env
```

Start the development server:

```bash
npm run dev
```

The default local URL is:

```text
http://127.0.0.1:5173/
```

## 4. npm Commands

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Vite development server |
| `npm run build` | Build the production bundle in `dist/` |
| `npm run preview` | Preview the production bundle locally |
| `npm test` | Run Vitest unit tests |
| `npm run test:e2e` | Run the four-page Chrome smoke test; the development server must use port 5173 |

## 5. Environment Variables

The template is stored in [`.env.example`](./.env.example).

### `VITE_USE_MOCK_API`

```env
VITE_USE_MOCK_API=true
```

- `true`: services return data from `src/mocks`.
- `false`: services call the backend through `apiClient.js`.

### `VITE_API_BASE_URL`

```env
VITE_API_BASE_URL=http://localhost:8080/api
```

This is the base URL for backend requests. Views and components must not call `fetch` directly. All requests must pass through `src/services`.

### `VITE_MAP_TILE_URL`

```env
VITE_MAP_TILE_URL=https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png
```

This controls the Leaflet tile source. A production deployment must verify tile-provider terms, request limits, caching rules, and attribution requirements.

Environment changes require restarting Vite.

## 6. Application Routes

Routes are defined in `src/router/index.js`.

```text
/
└── redirect to /plan

/plan
└── Plan Route
    └── submit to /routes

/routes
└── Route Results
    └── select and start route to /navigation

/navigation
└── Live Navigation
    └── crowd alert to /alternative-route

/alternative-route
└── Alternative Route
    └── confirm decision and return to /navigation
```

### `/plan`

Implemented by `src/views/PlanRouteView.vue`.

Responsibilities:

- Collect origin and destination.
- Request suggestions through `LocationSearchInput.vue`.
- Obtain browser coordinates through Geolocation.
- Convert coordinates into a place through `locationService.reverseGeocode()`.
- Collect crowd-level preference.
- Collect route-priority preference.
- Validate required fields.
- Call `routesStore.loadRoutes()`.
- Navigate to `/routes` after a successful request.

### `/routes`

Implemented by `src/views/RouteResultsView.vue`.

Responsibilities:

- Display the origin and destination stored on the first page.
- Show route options on a Leaflet map.
- Display Calmest, Balanced, and Fastest route cards.
- Save the selected route in the routes store.
- Show the recommended-route explanation dialog.
- Refresh route conditions.
- Render Data Unavailable and No Low-Crowd Route states.
- Initialise the navigation store before opening `/navigation`.

The result-state controls are currently prototype controls. In the final implementation, API status must control the rendered state automatically.

### `/navigation`

Implemented by `src/views/LiveNavigationView.vue`.

Responsibilities:

- Display the current navigation instruction.
- Display the next instruction, remaining time, and distance.
- Display the active route and user position on a Leaflet map.
- Display current sensory load and crowd level.
- Refresh navigation conditions.
- Expand and collapse the route overview.
- Demonstrate a crowd-level increase.
- Display the crowd alert dialog.
- Keep the current route or open `/alternative-route`.
- Display end-navigation confirmation.

The crowd increase is currently triggered by a demonstration control. The backend must eventually trigger it through location-update responses or a live channel.

### `/alternative-route`

Implemented by `src/views/AlternativeRouteView.vue`.

Responsibilities:

- Compare the current route with a calmer alternative.
- Display remaining time, distance, sensory load, and the affected area.
- Explain why the alternative was recommended.
- Display the lowest-exposure option when no route fully matches the preference.
- Let the user accept the alternative, retain the current route, or select the lowest-exposure route.
- Confirm every route decision before applying it.
- Return to `/navigation` after confirmation.

Decision confirmation currently updates frontend feedback and navigation only. Backend decision endpoints still need to be connected.

## 7. Directory Structure

```text
.
├── docs/
├── New Onboarding Prototypes/
├── public/
├── scripts/
├── src/
│   ├── assets/
│   ├── components/
│   │   ├── common/
│   │   ├── journey/
│   │   └── map/
│   ├── mocks/
│   ├── plugins/
│   ├── router/
│   ├── services/
│   ├── stores/
│   ├── utils/
│   └── views/
├── .env.example
├── index.html
├── package.json
├── README.md
└── vite.config.js
```

## 8. File Responsibilities

### Root Files

#### `index.html`

The Vite HTML entry point. It provides the Vue mount element and loads `src/main.js`.

#### `package.json`

Defines project metadata, npm commands, runtime dependencies, and test dependencies.

#### `package-lock.json`

Locks the dependency graph to produce consistent installations across machines.

#### `vite.config.js`

Registers the Vue Vite plugin and configures Vitest to use jsdom and global test APIs.

#### `.env.example`

Documents the supported environment variables for API mode, API URL, and map tiles.

#### `README.md`

The primary development, architecture, operation, testing, and handoff document.

### Application Entry Files

#### `src/main.js`

The application bootstrap file. It:

1. Imports Vue, Pinia, Router, Leaflet CSS, and global CSS.
2. Creates the Pinia instance.
3. Registers `persistedStatePlugin`.
4. Registers Vue Router.
5. Mounts the application on `#app`.

#### `src/App.vue`

The root Vue component. It renders `<RouterView />`, allowing Vue Router to supply the current page.

#### `src/style.css`

Contains global design tokens and shared presentation, including:

- Colour variables.
- Font definitions.
- Focus styles.
- Shared product-header styles.
- Single-column layout rules.
- Form cards.
- Location-field styles.
- Sensory preference controls.
- Primary action styles.
- Responsive breakpoints.
- Reduced-motion accessibility behaviour.

### Router

#### `src/router/index.js`

Registers the four business routes with `createWebHistory()`. It redirects `/` to `/plan` and resets scroll position after navigation.

### Views

#### `src/views/PlanRouteView.vue`

Owns the journey form. It reads and updates the journey store, calls location and route services, validates input, handles browser location, and opens the results page.

#### `src/views/RouteResultsView.vue`

Owns route comparison. It reads the routes store, displays route cards and a map, selects routes, shows exception states, opens route details, and starts navigation.

#### `src/views/LiveNavigationView.vue`

Owns active navigation. It reads the navigation store, displays instructions and conditions, refreshes the session, demonstrates a crowd alert, and handles route-overview and end-session dialogs.

#### `src/views/AlternativeRouteView.vue`

Owns rerouting decisions. It displays normal and no-match states, compares route metrics, confirms the user's choice, and returns to live navigation.

### Common Components

#### `src/components/common/AppHeader.vue`

A shared header used by all four pages. Props control title, subtitle, home path, and navigation icon. A named action slot lets each page provide its own header action.

#### `src/components/common/FeedbackToast.vue`

A shared accessible toast. It uses `aria-live="polite"` to announce refresh, selection, and confirmation messages.

### Journey Components

#### `src/components/journey/LocationSearchInput.vue`

A reusable place input component. It:

- Supports `v-model`.
- Debounces search by 180 milliseconds.
- Calls `locationService.searchLocations()`.
- Displays place names and addresses.
- Emits the full selected place object.
- Provides combobox ARIA state.
- Supports Escape to close suggestions.

### Map Components

#### `src/components/map/SensoryRouteMap.vue`

The shared Leaflet map. It:

- Creates and destroys the Leaflet instance with Vue lifecycle hooks.
- Loads OpenStreetMap tiles.
- Draws Calmest, Balanced, and Fastest route lines.
- Highlights the selected route.
- Displays origin, destination, and user position.
- Displays a high-density rectangle.
- Supports results and navigation modes.
- Includes a sensory-map legend.

Route coordinates are currently local prototype geometry. The final implementation should receive backend GeoJSON through props.

### Pinia Stores

#### `src/stores/journey.js`

Stores:

- Origin label and place object.
- Destination label and place object.
- Crowd preference.
- Route priority.

Its `routeRequest` getter transforms application state into the `/routes/plan` request payload.

#### `src/stores/routes.js`

Stores:

- Planned route list.
- Selected route ID.
- Last-updated label.
- Loading state.
- Error state.

Actions load routes, select a route, and refresh conditions for the selected or recommended route.

#### `src/stores/navigation.js`

Stores:

- Active navigation session.
- Alternative-route response.
- Last-updated label.
- Loading state.
- Error state.

Actions start navigation, load alternatives, refresh conditions, and simulate a high-crowd state for the prototype.

### Services

#### `src/services/apiClient.js`

The central HTTP client. It:

- Reads `VITE_API_BASE_URL`.
- Adds JSON request headers.
- Applies a default ten-second timeout.
- Uses `AbortController` for cancellation.
- Parses the `{ data: ... }` success envelope.
- Converts backend failures into `ApiError`.
- Normalises network failures and request timeouts.
- Exports the mock/real mode flag.

#### `src/services/locationService.js`

The location data boundary. In mock mode it filters `mockLocations` and creates a mock reverse-geocoded place. In real mode it calls `/places/search` and `/places/reverse-geocode`.

#### `src/services/routeService.js`

The route data boundary.

- `planRoutes()` returns cloned mock routes or calls `POST /routes/plan`.
- `refreshRouteConditions()` returns a mock timestamp or calls `GET /routes/{routeId}/conditions`.

#### `src/services/navigationService.js`

The navigation data boundary.

- `startNavigation()` creates a mock or real session.
- `getAlternativeRoutes()` obtains the alternative-route response.
- `refreshNavigationConditions()` obtains current session state.

Location updates, route decisions, and session termination still need service methods.

#### `src/services/routeService.test.js`

Verifies that mock route planning returns three independent records and includes a recommended route.

### Mock Data

#### `src/mocks/journey.js`

Contains the default journey, crowd-level options, and route-priority options.

#### `src/mocks/locations.js`

Contains Melbourne CBD place suggestions with names, addresses, coordinates, and supported-area flags.

#### `src/mocks/routes.js`

Contains the Calmest, Balanced, and Fastest route metrics used by the prototype.

#### `src/mocks/navigation.js`

Contains the mock live session, current route, calmer alternative, and lowest-exposure route.

### Plugins

#### `src/plugins/persistedState.js`

A Pinia plugin that serialises each store into Session Storage. It restores state after a browser refresh and clears data when the browser session ends.

### Utilities

#### `src/utils/cloneData.js`

Clones JSON-safe mock data through serialisation. This avoids depending on `structuredClone()`, which is unavailable in some older browsers and embedded WebViews.

### Tests

#### `src/stores/journey.test.js`

Verifies that the journey store produces the documented route-planning request structure.

#### `scripts/check-navigation.mjs`

Uses Playwright Core and the locally installed Chrome browser to execute:

```text
Plan Route
→ Route Results
→ Select Route
→ Live Navigation
→ Crowd Alert
→ Alternative Route
→ Confirm Choice
→ Live Navigation
```

It also collects console errors and uncaught page errors.

### API Documentation

#### `docs/api-contract.md`

Defines the frontend-backend contract, including:

- Success and error envelopes.
- Error codes.
- Place search and reverse geocoding.
- Route planning and route conditions.
- Navigation start, state, location updates, and termination.
- Alternative-route retrieval and decisions.
- GeoJSON coordinate order.
- Supported enumeration values.

### Public and Prototype Files

#### `public/favicon.svg`

A browser icon copied directly into the build output by Vite.

#### `public/icons.svg`

A public SVG asset that is not currently referenced by the application. It should be reviewed during final asset cleanup.

#### `New Onboarding Prototypes/*.html`

The four original HTML prototypes. They are design references and are not part of the Vue build.

#### `src/components/HelloWorld.vue`

An unused Vite starter component. It can be removed during final cleanup.

#### `src/assets/hero.png`, `src/assets/vue.svg`, and `src/assets/vite.svg`

Unused starter assets. They can be removed after confirming that no future design work requires them.

## 9. State and Data Flow

```text
PlanRouteView
  → journeyStore.routeRequest
  → routesStore.loadRoutes()
  → routeService.planRoutes()

RouteResultsView
  → routesStore.items
  → routesStore.selectRoute()
  → navigationStore.begin()

LiveNavigationView
  → navigationStore.session
  → navigationStore.refreshConditions()
  → navigationStore.simulateHighCrowd() for prototype testing

AlternativeRouteView
  → navigationStore.alternatives
  → route-decision confirmation
  → /navigation
```

## 10. Mock and Real API Modes

Views do not know whether data comes from mock files or the backend.

```text
Vue view
→ Pinia action
→ feature service
→ mock data or apiClient
→ backend API
```

Mock mode:

```env
VITE_USE_MOCK_API=true
```

Real mode:

```env
VITE_USE_MOCK_API=false
VITE_API_BASE_URL=http://localhost:8080/api
```

This boundary allows backend integration without rewriting the views.

## 11. Backend API Summary

The full JSON contract is in [`docs/api-contract.md`](./docs/api-contract.md).

| Method | Endpoint | Frontend purpose |
|---|---|---|
| GET | `/places/search` | Address suggestions |
| GET | `/places/reverse-geocode` | Convert GPS coordinates into a place |
| POST | `/routes/plan` | Calculate routes from journey preferences |
| GET | `/routes/{routeId}/conditions` | Refresh route sensory conditions |
| POST | `/navigation/start` | Create a navigation session |
| GET | `/navigation/{sessionId}` | Obtain current navigation state |
| POST | `/navigation/{sessionId}/location` | Submit the user's current position |
| GET | `/navigation/{sessionId}/alternative-route` | Obtain an alternative route |
| POST | `/navigation/{sessionId}/accept-alternative` | Accept the alternative route |
| POST | `/navigation/{sessionId}/keep-current` | Retain the current route |
| POST | `/navigation/{sessionId}/end` | End navigation |

### Response Envelope

Successful responses use:

```json
{
  "data": {}
}
```

Errors use:

```json
{
  "error": {
    "code": "NO_ROUTE_FOUND",
    "message": "No walking route was found.",
    "details": null
  }
}
```

### Important Enumerations

```text
Crowd level: low | moderate | high
Sensory load: low | moderate | high
Route priority: lowest-sensory-load | balanced | shortest-time
Data status: available | unavailable | stale
Navigation status: active | completed | ended | expired
```

### Coordinate Format

GeoJSON coordinates must use:

```text
[longitude, latitude]
```

Leaflet displays coordinates as:

```text
[latitude, longitude]
```

The frontend map adapter must perform this conversion when backend GeoJSON is connected.

## 12. Backend Integration Procedure

1. Implement every endpoint in `docs/api-contract.md`.
2. Configure CORS for the frontend origin.
3. Create `.env` from `.env.example`.
4. Set `VITE_USE_MOCK_API=false`.
5. Set the correct `VITE_API_BASE_URL`.
6. Implement the missing navigation decision, location, and end-session service methods.
7. Pass backend GeoJSON to `SensoryRouteMap.vue`.
8. Replace Route Results prototype state controls with store-derived API state.
9. Replace the crowd simulation control with location-response or live-channel updates.
10. Run unit, integration, and E2E tests against the backend.

## 13. Testing

Run unit tests:

```bash
npm test
```

Run a production build:

```bash
npm run build
```

Run the browser flow test:

```bash
npm run dev -- --host 127.0.0.1 --port 5173
npm run test:e2e
```

Current verified results:

```text
Production build: passed
Unit tests: 2 passed
Four-page Chrome smoke test: passed
Browser console errors during smoke test: 0
```

## 14. Accessibility

The current frontend includes:

- Semantic headings and sections.
- Button labels.
- Form labels.
- Keyboard focus styles.
- Accessible dialog roles.
- `aria-live` feedback.
- Combobox state for place suggestions.
- Reduced-motion support.
- Responsive layouts.

Before production, complete keyboard-only, screen-reader, zoom, contrast, and mobile-device testing.

## 15. Security and Privacy Notes

- The frontend must never contain database credentials.
- Authentication tokens should not be committed to source control.
- User location must only be transmitted over HTTPS.
- The backend must validate all coordinates and route identifiers.
- The backend must not trust crowd preference values from the client without validation.
- Location retention and consent requirements must be defined before production.
- `.env` files containing secrets must not be committed.

## 16. Production Completion Checklist

- [ ] Derive Route Results state automatically from API responses.
- [ ] Derive Alternative Route state automatically from API responses.
- [ ] Implement every navigation service method.
- [ ] Replace fixed map geometry with backend GeoJSON.
- [ ] Implement location polling or a live connection.
- [ ] Remove hidden legacy map templates and related CSS.
- [ ] Remove unused starter files and assets.
- [ ] Increase component, store, error, and accessibility test coverage.
- [ ] Test real API mode against the backend.
- [ ] Configure production deployment and environment variables.
- [ ] Configure CORS, authentication, and monitoring.
- [ ] Complete mobile-device and accessibility acceptance testing.

The frontend should only be marked production-ready after this checklist and the backend integration tests are complete.
