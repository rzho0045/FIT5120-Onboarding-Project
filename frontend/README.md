# UrbanEase Vue frontend

Vue 3, Pinia, Vue Router, and Leaflet implement the four-screen route-planning
and navigation flow. In normal operation all business data comes from FastAPI;
the optional frontend mocks are retained only for isolated UI development.

## Run

```bash
npm ci
cp .env.example .env
npm run dev -- --host 127.0.0.1
```

`VITE_USE_MOCK_API=false` and `VITE_API_BASE_URL=http://127.0.0.1:8000/api`
connect the frontend to the local backend. Vite variables are embedded at build
time, so hosted values must be configured before deployment builds.

## Verify

```bash
npm test
npm run build
npm run test:e2e
```

The E2E command expects the frontend at port 5173, the API at port 8000, and a
local Chrome installation. It exercises search, planning, route selection,
navigation, a location update, and accepting an alternative route.
