# UrbanEase — Handoff Notes (2026-08-10)

Branch: [`full-stack-integration`](https://github.com/rzho0045/FIT5120-Onboarding-Project/tree/full-stack-integration)

This covers one work session: took the data pipeline from "committed but
never loaded" to a fully populated, verified Supabase database, wired the
backend to real queries against it (including real walking directions —
see below), pulled in the frontend, and **verified all three layers work
together end-to-end through a real browser** — not just unit tests in
isolation. If you're hosting this, read the "For the hosting team" section
near the bottom first — it has the specific gotchas that will otherwise
cost you an hour.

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
- `routing_service.py` — **fully real, including actual routing.**
  `durationMinutes` / `distanceMetres` / `geometry` / `steps` come from
  **OpenRouteService** (real turn-by-turn walking directions, foot-walking
  profile, up to 3 genuinely distinct alternative paths per request — see
  `app/clients/routing_client.py`). `sensoryLoad` / `crowdExposure` are
  computed PER ROUTE by sampling real `sensory_score` readings along each
  route's own geometry (up to 8 points), not just at the shared
  origin/destination — so calmest/balanced/fastest can now genuinely
  differ, verified live: a real Flinders St → State Library trip came back
  moderate/moderate/high across 3 real distinct paths. `recommended` now
  reflects the request's actual `routePriority` instead of always being the
  first route. Needs an `ORS_API_KEY` env var (free tier at
  openrouteservice.org — ~2,000 requests/day).
- `navigation_service.py` — **untouched, fully mock.**
- Run: `cd backend`, create a venv, `pip install -r requirements.txt`, set
  `DATABASE_URL` and `ORS_API_KEY`, `uvicorn app.main:app --port 8000`. API
  at `http://127.0.0.1:8000/api`, docs at `/docs`.
- Tests: `pytest` — 8/8 passing as of this handoff, against the live
  database and the real OpenRouteService API (route-plan test now checks
  sanity ranges, not fixture-exact values, since responses are real).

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
6. **Supabase's pooler doesn't support psycopg3's auto-prepared statements.**
   Sampling sensory data along a route's real geometry runs the same query
   up to 8 times on one connection — enough to trip psycopg3's automatic
   server-side prepare after 5 executions. Supabase's port-6543 pooler is
   PgBouncer in transaction-pooling mode, which doesn't support prepared
   statements surviving across pooled backends, so this threw a real
   `DuplicatePreparedStatement` error. Fixed with `prepare_threshold=None`
   on that connection (see `routing_service.py`). If you add more DB code
   that runs repeated queries per connection, watch for this.
7. **`api.heigit.org` (OpenRouteService's announced URL migration) isn't
   live yet** — returned 404 on every plausible path as of 2026-08-10.
   Using `api.openrouteservice.org` (still works) until that migration
   actually completes; check `routing_client.py`'s `ORS_BASE_URL` comment
   before assuming it's still needed.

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

**Resolved this session**: real routing was the #1 gap in the previous
version of this doc — closed via OpenRouteService (see above). Remaining,
ranked:

1. **`get_conditions(route_id)` isn't route-specific** — no persisted
   route→location mapping exists yet (`JourneyRepository`/`RouteRepository`
   in `backend/app/repositories/` are still unimplemented `Protocol`s), so
   it falls back to the most recent reading city-wide rather than looking
   up the specific requested route's real sampled exposure. Now that real
   routes exist, this is a smaller lift than before — worth persisting
   `plan()`'s output so this can look it up properly.
2. **Sensory refuges aren't surfaced anywhere.** Data is real (64 rows,
   `is_refuge=true`) but no endpoint recommends them.
3. **`sensory_forecast` isn't wired to anything** — populated and
   queryable directly in Postgres, no `forecast_service.py` or endpoint
   exists yet.
4. **`navigation_service.py`** is fully mock — session start/end, location
   updates, and the "alternative route"/crowd-alert flow are all fixtures.
5. **`disruption`** — needs a live API integration decision, not more CSV
   searching.
6. **Repo layout inconsistency.** `main` branch nests the pipeline under
   `data-pipeline/`; this branch has it at root. This branch's history is
   also **unrelated** to `main`/`backend`/`frontend` (no common git
   ancestor), so a PR diff would look like almost everything is new.
7. **OpenRouteService free tier is rate-limited** (~2,000 requests/day,
   40/minute) and the API key used during this session is tied to whoever
   created it — get your own key for production/hosted use rather than
   sharing one across the team indefinitely.

---

## For the hosting team

**Three things to deploy:**

1. **Database** — already live on Supabase, nothing to do except get the
   connection string from whoever owns the project.
2. **Backend** (FastAPI) — any Python host works (Render/Railway/Fly.io all
   have suitable free tiers). Set `DATABASE_URL` (pooled, port 6543),
   `CORS_ORIGINS` (the deployed frontend's URL, comma-separated if more
   than one), and `ORS_API_KEY` (free key from openrouteservice.org — get
   your own rather than reusing the dev one, see "Known gaps" #7) as
   environment variables. Start command:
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

**Be upfront in any demo/submission** that `get_conditions(route_id)` isn't
route-specific yet (see "Known gaps" #1) — everything else in route
planning (geometry, duration, distance, sensory scoring) is now genuinely
real end to end.

---

## Quick verification commands

```powershell
# Data pipeline, from repo root
$env:DATABASE_URL = "postgresql://...pooler.supabase.com:6543/postgres"
python src\load.py --verify        # counts + sanity checks, no writes

# Backend, from backend/
$env:DATABASE_URL = "postgresql://...pooler.supabase.com:6543/postgres"
$env:ORS_API_KEY = "..."   # free key from openrouteservice.org
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000

# Frontend, from frontend/ (after copying .env.example to .env and
# setting VITE_USE_MOCK_API=false to hit the real backend above)
npm test
npm run dev   # http://localhost:5173
```
