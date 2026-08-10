# UrbanEase — Project Context

Sensory-aware walking navigation for Melbourne CBD, built for neurodivergent
and sensory-sensitive commuters. FIT5120 Team TE30.

Design anchor is a persona named Freddy: a 28-year-old who commutes into the
CBD daily and needs to avoid crowds, noise and sudden route changes. His line —
"I don't need the fastest route. I need the route that helps me arrive calm" —
is the product test. Shortest-path is not the goal.

Scope is a **dataset-backed prototype**. The app reads from our own database.
Live API integration and automatic rerouting are later iterations.

---

## Environment

- **Windows / PowerShell.** Give Windows commands, never bash.
- Python 3.14, packages in `data-pipeline/requirements.txt`
- Database: Supabase PostgreSQL + PostGIS, region `ap-northeast-1` (Tokyo)
- Connection via the **shared pooler on port 6543**. The direct connection on
  5432 is IPv6-only and fails on home networks.
- `DATABASE_URL` lives in the shell only, never in a committed file:
  `$env:DATABASE_URL = "postgresql://..."`

---

## Repository layout

```
data-pipeline/          this pipeline
  config.py             ALL settings: columns, thresholds, scope
  src/
    clean.py            raw CSV -> data/interim/
    transform.py        interim -> data/processed/ (scoring lives here)
    load.py             processed -> Supabase
    diagnose_live.py    one-off analysis, not part of the pipeline
  sql/01_schema.sql     DDL
  data/                 gitignored, never commit
frontend/               Vue 3 prototype (not yet pushed)
backend/                FastAPI, currently returns mock data (not yet pushed)
```

Run order: `clean.py` -> `transform.py` -> `load.py`. Each stage writes to disk
so a failure never costs the previous stage's work.

---

## Data sources

Four CSVs downloaded manually from data.melbourne.vic.gov.au, filtered to 2026,
living in `data-pipeline/data/raw/`:

| File | Contents |
|---|---|
| `ped_counts.csv` | Hourly pedestrian counts. Crowd signal. |
| `ped_sensors.csv` | Sensor coordinates. Joins on `Location_ID`. |
| `micro_readings.csv` | Microclimate readings incl. `Noise`. Wide format. |
| `live_counts.csv` | Per-minute counts, ~42 hours. Current conditions. |

Structural facts, verified from the files:

- Join key is **`Location_ID`**, not `sensor_id`. `Sensor_Name` is a label.
- `ped_counts` has **no datetime column**. It must be built from
  `Sensing_Date` + `HourDay`.
- `micro_readings` is **wide**: `Noise` is its own column beside
  `AirTemperature` and `PM25`. There is no type/value pair to filter.
- Microclimate coordinates come from the `LatLong` column **inside**
  `micro_readings.csv`.
- `microclimate-sensor-locations` (Site_ID) **does not join** to
  `microclimate-sensors-data` (Device_id) and describes hardware retired in
  2021. Do not reintroduce it.

---

## Decisions that were expensive to reach

These were settled empirically. Do not reverse them without new evidence.

**Live per-minute counts are SUMMED, never scaled.**
Verified against 371 location-hours present in both the historical and live
files: the sum of live minutes equals the historical hourly count exactly,
median ratio 1.000 in every coverage band from 1-9 minutes through 60. The feed
emits a row only for minutes with pedestrian activity — 26% of rows carry a
count of 2 or fewer, and there is one zero in 99,631 rows. Absent minutes are
quiet minutes. `minutes_observed` is descriptive metadata, **not** a
completeness measure. An earlier 20-minute floor discarded 62% of complete
records. See `src/diagnose_live.py`.

**Timestamps are Australia/Melbourne, and daylight saving is handled.**
5 April 2026 repeats 2am. `tz_localize` uses `ambiguous='NaT'` (89 rows dropped
from history); `.dt.floor()` calls pass `ambiguous=True`. Removing these
arguments crashes the pipeline.

**Noise matching radius is 400 m**, giving 48 of 113 locations coverage.
Measured alternatives: 200m→24, 300m→38, 500m→59, 750m→75, 1000m→85. Wider
radii improve the coverage number while weakening the claim that the microphone
represents that street. Locations without a match score crowd-only and are
flagged `data_status='partial'` (52.2% of rows).

**crowd_index is a citywide percentile, not per-sensor.**
A quiet lane at its personal busiest is still quiet. Sensory load depends on
how many people are actually present. Live readings are scored against the
**same historical distribution**, which is what lets the app say a street is
busy relative to what it normally does.

**The noise term is bias-checked.**
Mean shift from adding noise: +0.0000 across 204,430 rows, 51.2% pushed up.
It changes 16.5% of individual ratings without favouring a direction — it adds
information without bias. `transform.py` re-runs this check on every run; if
the shift moves away from zero, investigate before shipping.

---

## Current data state

- 113 CBD pedestrian locations (134 before the bounding box)
- 424,879 historical hourly records, Jan–Aug 2026
- 3,492 live hourly records
- 46,189 noise records across 10 devices
- 428,000 rows in `sensory_score`; 659,046 in `sensor_readings`
- Load distribution: 38.3% low, 35.1% moderate, 26.6% high

Face validity holds: highest-scoring locations are Elizabeth St, Melbourne
Central, Flinders La–Swanston. Lowest are Birrarung Marr, north Spencer St,
Queensberry–Errol. That matches how someone who knows Melbourne would rank them.

---

## Database schema

Tables: `locations`, `sensors`, `sensor_readings`, `sensory_score`,
`sensory_forecast`, `disruption`, `saved_location`. Full DDL in
`sql/01_schema.sql`.

Enums match `api-contract.md` exactly, so no translation layer is needed:
- `sensory_level`: `low | moderate | high`
- `data_status`: `available | unavailable | stale | partial`

`locations.geom` is a generated `GEOGRAPHY(POINT, 4326)` column with a GIST
index. Spatial queries work — verified by nearest-neighbour lookup against
Flinders Street Station.

Loading is idempotent: unique constraints plus `ON CONFLICT DO NOTHING`.
Batches of 20,000 commit independently and reconnect on failure, because the
shared pooler drops single transactions that stream hundreds of thousands of
rows.

---

## What's next

1. **Connect the backend to the database.** `backend/app/services/` currently
   returns static mocks. `routing_service.py` and `place_service.py` should
   query `sensory_score` and `locations`. The API contract is already written
   and the enums already align.
2. **Populate `sensory_forecast`.** Schema is ready, model is not. Seven months
   gives strong hour-of-day and day-of-week signal; it cannot give seasonality.
3. **`is_refuge` is `False` for every location.** Freddy's persona lists
   "sensory refuge recommendations" as a need and no current dataset supports
   it. Candidate source: the Landmarks and Places of Interest dataset. This
   gap should be named in documentation, not quietly ignored.
4. **`disruption` is empty.** Candidate source "City Activities and Planned
   Works" no longer exists at its known dataset ID on the portal as of
   2026-08-10 (confirmed via the portal's own API, not just a dead link).
   Disruptions are inherently time-sensitive, so this table probably wants a
   live API integration rather than another frozen CSV snapshot — a
   different shape of work than the rest of this pipeline.
5. **`saved_location` — decided, 2026-08-10: dropped.** Preferences stay
   client-side for the MVP rather than server-side. Removed from
   sql/01_schema.sql; if the feature returns later, design it fresh rather
   than resurrecting the old definition.

---

## Working principles

**Verify against the data; do not assume.** Every structural fact above was
read from the actual files. Two assumptions in this project were wrong and both
would have caused silent damage: a noise start date taken from one unsorted row
(understating our own coverage), and a completeness threshold that would have
destroyed 62% of the live dataset. When a rule depends on how the data
behaves, measure it and put the evidence in a comment.

**Print what you drop.** Every cleaning step reports its row-count delta. A
step that silently discards half the data is a bug nobody notices until the
demo.

**Keep scoring explainable.** A weighted sum, not a learned model. "Why is this
street rated high?" must have a one-sentence answer.

**One file at a time.** Deliver a file, verify its output, then move to the
next. Do not create or modify files that were not asked for.
