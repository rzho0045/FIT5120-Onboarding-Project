# UrbanEase FastAPI backend

The backend exposes place search, route planning, live route conditions, and
navigation-session APIs under `/api`. It reads locations and sensory scores
from PostgreSQL/PostGIS and persists journeys, route options, and navigation
sessions in the same database.

## Run

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Required: `DATABASE_URL`. Optional: `OPENROUTESERVICE_API_KEY`. Configure
`CORS_ORIGINS` as a comma-separated list of frontend origins.

For Supabase's transaction pooler, use port 6543. The database adapter disables
prepared statements for compatibility.

## Verify

```bash
.venv/bin/python -m pytest -q
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/health/database
```

OpenAPI documentation is available at `/docs`. The canonical request and
response shapes are in `docs/api-contract.md`.
