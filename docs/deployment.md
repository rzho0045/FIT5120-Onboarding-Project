# Railway demo deployment

Deploy this isolated monorepo as two Railway services backed by Supabase
PostgreSQL/PostGIS. Secrets remain Railway service variables and are never
stored in Git.

## 1. Prepare the hosted database

1. Create a Supabase project with PostGIS available.
2. Copy its shared transaction-pooler connection string (port `6543`).
3. Set that URL as `DATABASE_URL` in your local shell.
4. From the repository root run:

```bash
.pipeline-venv/bin/python src/load.py --schema
.pipeline-venv/bin/python src/load.py --verify
```

This applies `sql/01_schema.sql` and loads the processed datasets. Loading is
idempotent. The backend disables prepared statements for transaction-pooler
compatibility.

## 2. Create the backend service

Create a Railway service from this GitHub repository and configure:

- Root Directory: `/backend`
- Config File Path: `/backend/railway.toml`
- Generate a public domain.

Set these service variables:

```env
DATABASE_URL=postgresql://...
DATABASE_CONNECT_TIMEOUT=10
OPENROUTESERVICE_API_KEY=your-key
OPENROUTESERVICE_BASE_URL=https://api.openrouteservice.org
CORS_ORIGINS=https://your-frontend-domain.up.railway.app
```

The health check uses `/api/health/database`, so Railway will reject a deploy
whose database or required schema is unavailable.

## 3. Create the frontend service

Create a second service from the same repository and configure:

- Root Directory: `/frontend`
- Config File Path: `/frontend/railway.toml`
- Generate a public domain.

Set these build-time variables:

```env
VITE_USE_MOCK_API=false
VITE_API_BASE_URL=https://your-backend-domain.up.railway.app/api
VITE_MAP_TILE_URL=https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png
```

Redeploy the frontend whenever a `VITE_` value changes. The included static
server provides SPA fallback so direct Vue Router URLs work.

After Railway assigns the frontend domain, update backend `CORS_ORIGINS` to its
exact `https://` origin and redeploy the backend.

## 4. Online acceptance

Verify:

- backend `/api/health` and `/api/health/database` return `200`;
- place search returns database locations;
- route planning returns real OpenRouteService street geometry;
- three route cards render with PostGIS sensory ratings;
- navigation start, location update, alternative accept/keep, and end work;
- an ended session returns `404`;
- directly opening `/plan`, `/routes`, and `/navigation` does not produce a
  platform 404.

Railway references:

- https://docs.railway.com/deployments/monorepo
- https://docs.railway.com/variables
- https://docs.railway.com/deployments/troubleshooting/no-start-command-could-be-found
