# UrbanEase — Handoff Notes (2026-08-10)

Branch: [`data-pipeline-backend-updates`](https://github.com/rzho0045/FIT5120-Onboarding-Project/tree/data-pipeline-backend-updates)
PR: https://github.com/rzho0045/FIT5120-Onboarding-Project/compare/main...data-pipeline-backend-updates?expand=1

This covers one work session: took the data pipeline from "committed but
never loaded" to a fully populated, verified Supabase database, wired two
of the three backend services to real queries against it, then pulled in
the frontend and **verified all three layers work together end-to-end
through a real browser** — not just unit tests in isolation. If you're
hosting this, read the "For the hosting team" section near the bottom
first — it has the specific gotchas that will otherwise cost you an hour.

---

## What's actually working right now

**Database (Supabase, ap-northeast-1/Tokyo, pooled connection on port 6543):**

| table | rows | notes |
|---|---|---|
| `locations` | 177 | 113 pedestrian sensors + 64 sensory refuges |
| `sensors` | 113 | |
| `sensor_readings` | 659,046 | |
| `sensory_score` | 428,000 | historical + live, composite crowd/noise |
| `sensory_forecast` | 14,319 | climatology, 1 week ahead, 86 of 113 locations |
| `disruption` | 0 | candidate dataset no longer exists on the portal |
| `saved_location` | — | table dropped (decision log below) |

To reload from scratch: `python src/clean.py && python src/transform.py &&
python src/forecast.py && python src/load.py --schema`. `DATABASE_URL` must
be set in the shell first (pooled connection string, port 6543 — the direct
5432 connection needs IPv6). **I don't have a safe way to hand you the
password through this doc** — get it from whoever owns the Supabase
project. ⚠️ It *was* pasted in plaintext into a Claude Code chat during this
session — worth rotating if that transcript isn't private to you.

**Backend (`backend/`, pulled from the team's `backend` branch, edited locally):**

- `place_service.py` — **fully real.** Search does an ILIKE match against
  `locations.location_name`; reverse-geocode does a PostGIS nearest-neighbour
  lookup. Both surface the 64 refuge locations too, not just sensors.
- `routing_service.py` — **partially real.** `sensoryLoad` / `crowdExposure`
  / `sensoryDataStatus` are genuine queries against `sensory_score`.
  `durationMinutes` / `distanceMetres` / route `geometry` / `steps` are still
  Phase 1 mock fixtures — **there is no routing provider**, and the database
  has sensor points, not a street network. Biggest functional gap — see below.
- `navigation_service.py` — **untouched, fully mock.**
- Run: `cd backend`, create a venv, `pip install -r requirements.txt`, set
  `DATABASE_URL`, `uvicorn app.main:app --port 8000`. API at
  `http://127.0.0.1:8000/api`, docs at `/docs`.
- Tests: `pytest` — 8/8 passing as of this handoff, against the live database.

**Frontend (`frontend/`, pulled from the team's `frontend` branch, configured locally):**

- Vue 3 + Pinia + Vue Router + Leaflet, already fairly complete: route
  planning, results comparison, live navigation, alternative-route flow, map
  rendering, its own unit tests.
- Defaults to **mock mode** (`VITE_USE_MOCK_API=true` in `.env.example`) so
  it runs standalone without a backend. To point it at the real backend,
  copy `.env.example` to `.env` and set `VITE_USE_MOCK_API=false`.
- Run: `cd frontend`, `npm install`, `npm run dev` — serves at
  `http://localhost:5173`.
- Tests: `npm test` (vitest, always runs in mock mode via `.env.test` — see
  gotcha #2 below) and `npm run test:e2e` (Playwright smoke test — **hardcodes
  a macOS Chrome path**, will not run as-is on Windows; see gotcha #3).
- **Verified for real**, not just by code review: ran both dev servers,
  drove the actual UI in headless Chromium via Playwright through
  search → route-plan → results, confirmed every network request hit the
  real backend/database and rendered correctly on screen, then re-ran both
  test suites to confirm nothing regressed. This is real evidence the three
  layers integrate, not an assumption.

---

## Gotchas found this session (all fixed, but know about them)

1. **`localhost` vs `127.0.0.1` (IPv4/IPv6).** Vite 8's dev server and
   uvicorn both default to binding *only* one of `[::1]` (IPv6) or
   `127.0.0.1` (IPv4) depending on the tool. On this machine, `localhost`
   sometimes resolved to the IPv6 address first, causing `fetch()` calls to
   fail **silently** — no HTTP response, no error surfaced anywhere obvious,
   just a search box stuck on "searching…" forever. Fixed by pointing
   `VITE_API_BASE_URL` at `127.0.0.1:8000` explicitly rather than
   `localhost:8000`. If you deploy behind real domains this won't come up,
   but it will bite the next person testing locally on Windows if they
   don't know to look for it.
2. **Frontend test isolation.** `routeService.test.js` is named "in mock
   mode" but nothing enforced that — it silently broke the moment a
   developer's local `.env` was set to hit a real backend (exactly what
   this session did). Fixed with `frontend/.env.test` pinning
   `VITE_USE_MOCK_API=true` for test runs regardless of the dev `.env`.
   Needed a matching change in the **root** `.gitignore` too — its existing
   `.env.*` / `!.env.example` secret-hiding rule was also catching
   `frontend/.env.test` since gitignore rules cascade into subdirectories;
   added `!.env.test`.
3. **`.env.example` pointed at the wrong port.** Said `8080`; the backend's
   own README documents `8000` as the real default. Fixed in
   `frontend/.env.example`.
4. **`frontend/scripts/check-navigation.mjs` hardcodes a macOS Chrome path**
   (`/Applications/Google Chrome.app/...`). Left as-is since it wasn't part
   of this session's scope, but it will fail immediately for any Windows
   developer running `npm run test:e2e`. Worth making the executable path
   configurable (env var, or drop `playwright-core` for full `playwright`
   with bundled browsers) if Windows dev machines are in play.
5. **Node.js wasn't installed** on this machine at all before this session
   — installed via `winget install OpenJS.NodeJS.LTS` (v24.19.0). Not a code
   issue, just flagging in case the hosting environment needs it provisioned
   too.

---

## Decisions made this session (also logged in sql/01_schema.sql)

1. **`sensory_forecast`** — climatology model (mean historical composite
   score per location, per day-of-week + hour-of-day), 1 week horizon.
   Confidence column calibrated from measured per-cell observation counts
   (median 31), not guessed.
2. **`is_refuge`** — sourced from the City of Melbourne "Landmarks and
   Places of Interest" dataset. Added as **new rows** in `locations`
   (`location_type='sensory_refuge'`, IDs starting at 100,000), not a flag
   on existing sensor points. Sub-theme inclusion list was a product call,
   confirmed before building — see `config.py`'s `REFUGE_SUB_THEMES`.
3. **`disruption`** — left empty. The candidate dataset ("City Activities
   and Planned Works") no longer exists at its known ID on the portal (the
   portal's own API returns "does not exist", not just a dead link), and
   the portal's full-text search API appears broken (returns identical
   results regardless of query). Disruptions are inherently time-sensitive,
   so this probably wants a live API integration, not another frozen CSV.
4. **`saved_location`** — dropped from the schema entirely. Preferences
   stay client-side for the MVP rather than server-side.
5. **`CLAUDE.md` was deleted** from this branch (by request, merged in from
   a remote change) — this doc (`HANDOFF.md`) is the current source of
   truth for what's been done and why.

---

## Known gaps — ranked by what actually blocks the product

1. **No routing provider.** The product's pitch — "the calmest route, not
   the fastest" — needs comparing multiple *real* paths by sensory
   exposure. Right now all three route options share one fixed
   straight-line fixture and, since there's no way to differentiate real
   paths, the *same* real sensory reading too. Needs: pick a provider
   (OSRM self-hosted, Mapbox, Google Directions, GraphHopper...), implement
   `RoutingProvider` in `backend/app/clients/routing_client.py`, then use
   `sensory_score` to re-rank real path alternatives.
2. **`get_conditions(route_id)` isn't route-specific** — no persisted
   route→location mapping exists yet (`JourneyRepository`/`RouteRepository`
   in `backend/app/repositories/` are still unimplemented `Protocol`s).
   Downstream of #1 anyway.
3. **Sensory refuges aren't surfaced anywhere.** Data is real (64 rows,
   `is_refuge=true`) but no endpoint recommends them.
4. **`sensory_forecast` isn't wired to anything** — populated and
   queryable directly in Postgres, no `forecast_service.py` or endpoint
   exists yet.
5. **`navigation_service.py`** is fully mock — session start/end, location
   updates, and the "alternative route"/crowd-alert flow are all fixtures.
6. **`disruption`** — needs a live API integration decision, not more CSV
   searching.
7. **Repo layout inconsistency.** `main` branch nests the pipeline under
   `data-pipeline/`; this branch has it at root. This branch's history is
   also **unrelated** to `main`/`backend`/`frontend` (no common git
   ancestor), so the PR diff looks like almost everything is new.

---

## For the hosting team

**Three things to deploy:**

1. **Database** — already live on Supabase, nothing to do except get the
   connection string from whoever owns the project.
2. **Backend** (FastAPI) — any Python host works (Render/Railway/Fly.io all
   have suitable free tiers). Set `DATABASE_URL` (pooled, port 6543) and
   `CORS_ORIGINS` (the deployed frontend's URL, comma-separated if more
   than one) as environment variables. Start command:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. **Frontend** (Vue/Vite) — static build, deploys trivially to
   Vercel/Netlify/Cloudflare Pages. Build command `npm run build`, output
   directory `dist/`. Set `VITE_USE_MOCK_API=false` and
   `VITE_API_BASE_URL=<deployed backend URL>/api` as build-time env vars —
   Vite bakes these into the build, so they must be set *before* building,
   not after deploy.

**Order matters**: deploy the backend first, get its real URL, *then* build
the frontend with that URL baked in. Don't reuse the `localhost`/`127.0.0.1`
values from local dev — those gotchas above are local-only; real hosted
domains won't have the IPv4/IPv6 ambiguity issue, but the frontend still
needs the *correct* deployed backend URL, not a placeholder.

**Be upfront in any demo/submission** that route geometry, duration, and
distance are Phase 1 mock fixtures — only the sensory/crowd data is real.
See "Known gaps" #1 above.

---

## Quick verification commands

```powershell
# Data pipeline, from repo root
$env:DATABASE_URL = "postgresql://...pooler.supabase.com:6543/postgres"
python src\load.py --verify        # counts + sanity checks, no writes

# Backend, from backend/
$env:DATABASE_URL = "postgresql://...pooler.supabase.com:6543/postgres"
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000

# Frontend, from frontend/ (after copying .env.example to .env and
# setting VITE_USE_MOCK_API=false to hit the real backend above)
npm test
npm run dev   # http://localhost:5173
```
