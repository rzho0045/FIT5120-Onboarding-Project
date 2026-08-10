"""
UrbanEase — central pipeline configuration.

NOT a script. This module holds settings the other scripts import. Running it
directly does nothing; use `python -c "import config"` only to check it loads.

Column names below were read from the actual CSV exports downloaded on
2026-08-09, not from documentation. Header casing is preserved exactly.
"""

from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"

for _d in (RAW, INTERIM, PROCESSED):
    _d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Source files
# --------------------------------------------------------------------------
# Downloaded manually from data.melbourne.vic.gov.au, filtered to 2026 on the
# portal before export. Because the app is dataset-backed rather than
# API-backed, these are a frozen snapshot — record the download date in your
# documentation and do not silently refresh them mid-assessment.

SOURCE_FILES = {
    "ped_counts": {
        "file": "ped_counts.csv",
        "dataset_id": "pedestrian-counting-system-monthly-counts-per-hour",
        "grain": "one row per location per hour",
        "role": "Primary crowd signal",
    },
    "ped_sensors": {
        "file": "ped_sensors.csv",
        "dataset_id": "pedestrian-counting-system-sensor-locations",
        "grain": "one row per sensor location",
        "role": "Coordinates for pedestrian counts",
    },
    "micro_readings": {
        "file": "micro_readings.csv",
        "dataset_id": "microclimate-sensors-data",
        "grain": "one row per device per 15 minutes, WIDE format",
        "role": "Noise signal, plus coordinates inline",
    },
    "live_counts": {
        "file": "live_counts.csv",
        "dataset_id": "pedestrian-counting-system-past-hour-counts-per-minute",
        "grain": "one row per location per MINUTE",
        "role": "Current conditions layer — feeds /routes/{id}/conditions "
                "and the live navigation crowd alert",
    },
}

# THE TWO PEDESTRIAN FILES DO DIFFERENT JOBS. Do not merge them.
#
#   ped_counts  (hourly, ~7 months) -> builds the crowd distribution and the
#                                      low/moderate/high thresholds; trains
#                                      any forecast model.
#   live_counts (per-minute, ~42 h) -> supplies the current reading, graded
#                                      against those thresholds.
#
# Per-minute counts are roughly 1/60th the magnitude of hourly counts. Scoring
# a raw minute value against the hourly distribution would rate every location
# 'low' permanently, and would look plausible enough to go unnoticed. Minutes
# are therefore summed to whole hours before any comparison.

# micro_sensors.csv is deliberately NOT used.
#
# Its key is Site_ID (e.g. 1005) while micro_readings.csv keys on Device_id
# (e.g. ICTMicroclimate-08). The two do not join. It also describes retired
# hardware — sampled rows carry End_Reading dates in 2021. Coordinates come
# from the LatLong column inside micro_readings.csv instead, which is current
# by definition because it ships with every reading.
#
# Delete the file rather than leaving it in data/raw/ to be picked up later by
# mistake.


# --------------------------------------------------------------------------
# Column mapping
# --------------------------------------------------------------------------
# Left  = canonical internal name used everywhere downstream.
# Right = exact header in the CSV export.

COLUMNS = {
    "ped_counts": {
        "location_id":  "Location_ID",
        "sensing_date": "Sensing_Date",      # date only, e.g. 2026-08-08
        "hour":         "HourDay",           # integer 0-23, separate column
        "count":        "Total_of_Directions",
        "sensor_name":  "Sensor_Name",
        "direction_1":  "Direction_1",       # retained for later analysis
        "direction_2":  "Direction_2",
    },
    "ped_sensors": {
        "location_id":   "Location_ID",
        "description":   "Sensor_Description",
        "sensor_name":   "Sensor_Name",
        "installed":     "Installation_Date",
        "note":          "Note",
        "siting":        "Location_Type",    # Outdoor / Indoor — NOT our
                                             # locations.location_type
        "status":        "Status",
        "latitude":      "Latitude",
        "longitude":     "Longitude",
    },
    "micro_readings": {
        "device_id":   "Device_id",
        "recorded_at": "Time",               # ISO 8601 with +10:00 offset
        "site_name":   "SensorLocation",
        "latlong":     "LatLong",            # "lat, lon" in ONE quoted field
        "noise_db":    "Noise",
    },
    "live_counts": {
        "location_id": "Location_ID",
        "recorded_at": "Sensing_DateTime",   # single ISO field, unlike the
                                             # historical file's split columns
        "count":       "Total_of_Directions",
        "direction_1": "Direction_1",
        "direction_2": "Direction_2",
    },
}

# The timestamp in ped_counts.csv is split across two columns and must be
# rebuilt as Sensing_Date + HourDay hours, in Australia/Melbourne. There is no
# single datetime field in that export.

# micro_readings.csv is WIDE: Noise is its own column sitting alongside
# AirTemperature, PM25 and the rest. There is no type/value pair to filter on.
# Every other measurement column is ignored — we read Noise and nothing else.


# --------------------------------------------------------------------------
# Scope
# --------------------------------------------------------------------------
TZ = "Australia/Melbourne"

# Bounding box applies to PEDESTRIAN SENSORS ONLY.
#
# Microclimate devices are deliberately left unfiltered: some sit just outside
# this box (Rod Laver Arena is past the eastern edge) but can still be the
# nearest noise source to a sensor inside it. Matching is by radius, so
# devices that are genuinely too far away exclude themselves.
CBD_BBOX = {
    "lat_min": -37.8270,
    "lat_max": -37.8030,
    "lon_min": 144.9450,
    "lon_max": 144.9800,
}

HISTORY_START = "2026-01-01"

# COVERAGE IS MEASURED, NOT ASSUMED.
#
# An earlier version of this file asserted noise began 2026-04-29, taken from
# the first row of an unsorted export. Measuring it properly showed noise
# actually spans the full window (~46k hourly records, 10 devices, Jan-Aug).
# clean.py now prints the real min and max for every source; use those printed
# figures in any documentation rather than a date written here.
#
# The genuine limitation is SPATIAL, not temporal: 10 noise devices serve 113
# pedestrian locations, so most locations have no noise source within range and
# score crowd-only. transform.py prints the exact match count.


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
SCORING = {
    "w_crowd": 0.70,
    "w_noise": 0.30,

    # Noise normalisation, decibels. <= quiet_db maps to 0.0, >= loud_db to 1.0.
    "quiet_db": 45.0,
    "loud_db": 85.0,

    # composite -> low | moderate | high, matching the API contract enum.
    "moderate_at": 0.40,
    "high_at": 0.70,

    # A microclimate device is matched to a pedestrian sensor only within this
    # radius. Beyond it noise is recorded as unknown rather than guessed —
    # which is what drives the frontend's "Sensory Data Unavailable" state.
    # About 20 devices serve roughly 100 pedestrian sensors, so expect most
    # locations to have no match.
    "noise_match_radius_m": 400,
}


# --------------------------------------------------------------------------
# Data quality rules
# --------------------------------------------------------------------------
QUALITY = {
    "max_plausible_hourly_count": 20000,
    "min_db": 20.0,
    "max_db": 120.0,
    # Minimum valid hours before a location is considered characterisable.
    # Lowered from the three-year default because the window is now ~7 months:
    # a full month of hourly data is about 720 rows.
    "min_hours_per_location": 200,
    # NO minutes-per-hour threshold. Verified empirically on 2026-08-09 by
    # src/diagnose_live.py: across 371 location-hours appearing in BOTH the
    # historical and live files, the sum of live minutes equalled the
    # historical hourly count exactly (median ratio 1.000 in every coverage
    # band, from 1-9 minutes through to 60).
    #
    # The feed emits a row only for minutes with pedestrian activity — 26% of
    # rows carry a count of 2 or fewer and there is a single zero in 99,631
    # rows. Absent minutes are therefore quiet minutes, not lost data.
    #
    # minutes_observed is retained as descriptive metadata only. It is NOT a
    # completeness measure, and must not be used to filter or to scale: an
    # earlier 20-minute floor discarded 62% of live records that were complete.
}


# --------------------------------------------------------------------------
# Target database
# --------------------------------------------------------------------------
# Supabase POOLED connection string (port 6543). The direct connection needs
# IPv6. Set in PowerShell with:
#   $env:DATABASE_URL = "postgresql://..."
# Never commit it.
DB_URL_ENV = "DATABASE_URL"