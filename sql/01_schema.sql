-- UrbanEase — database schema
-- Target: PostgreSQL 15+ with PostGIS, hosted (Supabase, ap-southeast-2).
-- Follows the ERD in the onboarding deck. Enum values match api-contract.md
-- exactly so no translation layer is needed between database and API.

CREATE EXTENSION IF NOT EXISTS postgis;

-- --------------------------------------------------------------------------
-- Enumerations — mirror the API contract
-- --------------------------------------------------------------------------
DO $$ BEGIN
    CREATE TYPE sensory_level AS ENUM ('low', 'moderate', 'high');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE data_status AS ENUM ('available', 'unavailable', 'stale', 'partial');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;


-- --------------------------------------------------------------------------
-- LOCATIONS — the spatial anchor
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS locations (
    location_id     INTEGER PRIMARY KEY,
    location_name   TEXT,
    location_type   TEXT NOT NULL,
    latitude        DOUBLE PRECISION NOT NULL,
    longitude       DOUBLE PRECISION NOT NULL,
    is_refuge       BOOLEAN NOT NULL DEFAULT FALSE,
    -- Generated geometry keeps lat/lon and the spatial column from drifting
    -- apart. SRID 4326 is WGS84, matching the GeoJSON the frontend expects.
    geom            GEOGRAPHY(POINT, 4326)
                    GENERATED ALWAYS AS
                    (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography)
                    STORED,
    CONSTRAINT lat_in_range CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT lon_in_range CHECK (longitude BETWEEN -180 AND 180)
);

CREATE INDEX IF NOT EXISTS idx_locations_geom ON locations USING GIST (geom);


-- --------------------------------------------------------------------------
-- SENSORS
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sensors (
    sensor_id       INTEGER PRIMARY KEY,
    location_id     INTEGER NOT NULL REFERENCES locations(location_id)
                        ON DELETE CASCADE,
    sensor_type     TEXT NOT NULL,
    status          TEXT
);

CREATE INDEX IF NOT EXISTS idx_sensors_location ON sensors(location_id);


-- --------------------------------------------------------------------------
-- SENSOR_READINGS — long format observation store
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sensor_readings (
    reading_id      BIGSERIAL PRIMARY KEY,
    sensor_id       INTEGER NOT NULL REFERENCES sensors(sensor_id)
                        ON DELETE CASCADE,
    recorded_at     TIMESTAMPTZ NOT NULL,
    reading_type    TEXT NOT NULL,
    reading_value   DOUBLE PRECISION NOT NULL,
    -- One observation per sensor, per type, per timestamp. This constraint is
    -- what makes re-running the loader safe: a repeat load conflicts rather
    -- than silently doubling the data.
    CONSTRAINT uq_reading UNIQUE (sensor_id, recorded_at, reading_type)
);

CREATE INDEX IF NOT EXISTS idx_readings_sensor_time
    ON sensor_readings(sensor_id, recorded_at DESC);


-- --------------------------------------------------------------------------
-- DISRUPTION — construction and planned works
-- (populated from the City Activities and Planned Works dataset)
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS disruption (
    disruption_id   BIGSERIAL PRIMARY KEY,
    location_id     INTEGER REFERENCES locations(location_id) ON DELETE SET NULL,
    disruption_type TEXT NOT NULL,
    description     TEXT,
    start_dt        TIMESTAMPTZ,
    end_dt          TIMESTAMPTZ,
    data_sources    TEXT,
    CONSTRAINT valid_window CHECK (end_dt IS NULL OR start_dt IS NULL
                                   OR end_dt >= start_dt)
);

CREATE INDEX IF NOT EXISTS idx_disruption_window ON disruption(start_dt, end_dt);


-- --------------------------------------------------------------------------
-- SENSORY_SCORE — observed conditions, one row per location per hour
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sensory_score (
    score_id        BIGSERIAL PRIMARY KEY,
    location_id     INTEGER NOT NULL REFERENCES locations(location_id)
                        ON DELETE CASCADE,
    valid_from      TIMESTAMPTZ NOT NULL,
    crowd_index     NUMERIC(5,4),
    noise_index     NUMERIC(5,4),
    composite_score NUMERIC(5,4) NOT NULL,
    sensory_load    sensory_level NOT NULL,
    data_status     data_status NOT NULL DEFAULT 'available',
    -- 'historical' from the monthly hourly export, 'live' from the per-minute
    -- feed. Where both cover an hour, live supersedes historical upstream.
    source          TEXT NOT NULL DEFAULT 'historical',
    CONSTRAINT uq_score UNIQUE (location_id, valid_from),
    CONSTRAINT crowd_normalised CHECK (crowd_index IS NULL
                                       OR crowd_index BETWEEN 0 AND 1),
    CONSTRAINT noise_normalised CHECK (noise_index IS NULL
                                       OR noise_index BETWEEN 0 AND 1),
    CONSTRAINT composite_normalised CHECK (composite_score BETWEEN 0 AND 1)
);

CREATE INDEX IF NOT EXISTS idx_score_location_time
    ON sensory_score(location_id, valid_from DESC);


-- --------------------------------------------------------------------------
-- SENSORY_FORECAST — predicted conditions
-- target_dt is the hour being predicted; generated_at is when the prediction
-- was made. Keeping both is what lets you evaluate forecast accuracy later,
-- and it is the distinction most student projects collapse by mistake.
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sensory_forecast (
    forecast_id         BIGSERIAL PRIMARY KEY,
    location_id         INTEGER NOT NULL REFERENCES locations(location_id)
                            ON DELETE CASCADE,
    target_dt           TIMESTAMPTZ NOT NULL,
    generated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    predicted_composite NUMERIC(5,4) NOT NULL,
    predicted_load      sensory_level NOT NULL,
    confidence          NUMERIC(5,4),
    model_version       TEXT,
    CONSTRAINT uq_forecast UNIQUE (location_id, target_dt, generated_at),
    CONSTRAINT forecast_normalised CHECK (predicted_composite BETWEEN 0 AND 1)
);

CREATE INDEX IF NOT EXISTS idx_forecast_lookup
    ON sensory_forecast(location_id, target_dt);


-- --------------------------------------------------------------------------
-- SAVED_LOCATION
--
-- PRIVACY NOTE. The security slide commits to not permanently storing user
-- location or preferences. This table therefore holds no user identifier and
-- no coordinates of its own — only a reference to a public sensor location and
-- a label. If the team decides preferences stay client-side for the MVP,
-- drop this table entirely rather than leaving it empty; an unused table that
-- looks like it stores user data invites exactly the question you do not want
-- in a security review.
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS saved_location (
    saved_id        BIGSERIAL PRIMARY KEY,
    location_id     INTEGER NOT NULL REFERENCES locations(location_id)
                        ON DELETE CASCADE,
    label           TEXT,
    usual_departure TIME
);


-- --------------------------------------------------------------------------
-- Convenience view: latest known conditions per location
-- --------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_current_conditions AS
SELECT DISTINCT ON (s.location_id)
       s.location_id,
       l.location_name,
       l.latitude,
       l.longitude,
       s.valid_from,
       s.crowd_index,
       s.noise_index,
       s.composite_score,
       s.sensory_load,
       s.data_status
FROM sensory_score s
JOIN locations l ON l.location_id = s.location_id
ORDER BY s.location_id, s.valid_from DESC;
