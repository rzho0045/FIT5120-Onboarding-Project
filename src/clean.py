"""
Step 1 — Clean the four raw CSVs into data/interim/.

Cleaning means: rename to canonical columns, build usable timestamps, coerce
types, drop impossible records, deduplicate. It does not mean joining or
scoring — that is transform.py.

Every row removed is counted and printed. A cleaning step that silently drops
half your data is a bug you will not notice until the demo.

    python src/clean.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg  # noqa: E402


class Report:
    """Tracks row-count deltas so cleaning is never a black box."""

    def __init__(self, name: str, start_rows: int):
        self.name = name
        self.start = start_rows
        self.steps: list[tuple[str, int]] = []
        print(f"\n[{name}] {start_rows:,} rows read")

    def record(self, label: str, df: pd.DataFrame) -> pd.DataFrame:
        previous = self.steps[-1][1] if self.steps else self.start
        self.steps.append((label, len(df)))
        removed = previous - len(df)
        if removed:
            pct = 100 * removed / previous if previous else 0
            print(f"    {label:<36} -{removed:>9,} ({pct:5.2f}%)")
        else:
            print(f"    {label:<36} {'-':>10}")
        return df

    def done(self) -> None:
        end = self.steps[-1][1] if self.steps else self.start
        kept = 100 * end / self.start if self.start else 0
        print(f"    {'=' * 50}")
        print(f"    {'kept':<36} {end:>10,} ({kept:.1f}%)")


def read_csv(key: str, **kwargs) -> pd.DataFrame:
    """
    Read a raw file and rename to canonical column names.

    encoding='utf-8-sig' strips the byte-order mark that the portal's exports
    carry. Without it the first column arrives named '\ufeffLocation_ID' and
    every lookup against it fails for reasons that are invisible on screen.
    """
    path = cfg.RAW / cfg.SOURCE_FILES[key]["file"]
    if not path.exists():
        raise SystemExit(
            f"Missing {path}\n"
            f"Expected: {cfg.SOURCE_FILES[key]['file']} in data/raw/"
        )

    df = pd.read_csv(path, encoding="utf-8-sig", **kwargs)
    df.columns = [c.strip() for c in df.columns]

    mapping = cfg.COLUMNS[key]
    missing = [src for src in mapping.values() if src not in df.columns]
    if missing:
        raise SystemExit(
            f"{key}: expected columns not found: {missing}\n"
            f"File has: {list(df.columns)}\n"
            f"Fix COLUMNS['{key}'] in config.py."
        )

    return df.rename(columns={v: k for k, v in mapping.items()})


# --------------------------------------------------------------------------
# Pedestrian sensor locations
# --------------------------------------------------------------------------
def clean_ped_sensors() -> pd.DataFrame:
    df = read_csv("ped_sensors")
    rep = Report("ped_sensors", len(df))

    for col in ("location_id", "latitude", "longitude"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = rep.record("drop missing id or coordinates",
                    df.dropna(subset=["location_id", "latitude", "longitude"]))

    # Scope decision, not a quality rule — say so in your documentation.
    b = cfg.CBD_BBOX
    in_cbd = (df["latitude"].between(b["lat_min"], b["lat_max"])
              & df["longitude"].between(b["lon_min"], b["lon_max"]))
    df = rep.record("restrict to CBD bounding box", df[in_cbd])

    df = rep.record("deduplicate on location_id",
                    df.drop_duplicates(subset=["location_id"], keep="last"))

    df["location_id"] = df["location_id"].astype(int)
    rep.done()
    return df[["location_id", "description", "sensor_name", "siting",
               "status", "latitude", "longitude"]]


# --------------------------------------------------------------------------
# Historical hourly counts
# --------------------------------------------------------------------------
def clean_ped_counts(valid_ids: set[int]) -> pd.DataFrame:
    df = read_csv("ped_counts", low_memory=False)
    rep = Report("ped_counts", len(df))

    df["location_id"] = pd.to_numeric(df["location_id"], errors="coerce")
    df["count"] = pd.to_numeric(df["count"], errors="coerce")
    df["hour"] = pd.to_numeric(df["hour"], errors="coerce")

    # The timestamp does not exist in this file — it is assembled from
    # Sensing_Date plus HourDay. Localised to Melbourne because commuting
    # patterns are a local-time phenomenon: UTC would smear the morning peak
    # across two buckets and shift it twice a year with daylight saving.
    date = pd.to_datetime(df["sensing_date"], errors="coerce")
    df["recorded_at"] = date + pd.to_timedelta(df["hour"], unit="h")
    df["recorded_at"] = (df["recorded_at"]
                         .dt.tz_localize(cfg.TZ,
                                         ambiguous="NaT",
                                         nonexistent="NaT"))
    # ambiguous/nonexistent NaT: the hour repeated or skipped at a daylight
    # saving boundary. Two hours a year, dropped rather than guessed.

    df = rep.record("drop unparseable rows",
                    df.dropna(subset=["location_id", "count", "recorded_at"]))

    window_start = pd.Timestamp(cfg.HISTORY_START, tz=cfg.TZ)
    df = rep.record(f"restrict to >= {cfg.HISTORY_START}",
                    df[df["recorded_at"] >= window_start])

    df = rep.record("keep CBD locations only",
                    df[df["location_id"].isin(valid_ids)])

    df = rep.record("drop negative counts", df[df["count"] >= 0])
    df = rep.record("drop implausibly high counts",
                    df[df["count"] <= cfg.QUALITY["max_plausible_hourly_count"]])

    df = rep.record("deduplicate on (location, hour)",
                    df.drop_duplicates(subset=["location_id", "recorded_at"],
                                       keep="last"))

    # Locations with too little history cannot be characterised reliably.
    per_location = df.groupby("location_id").size()
    dense = per_location[
        per_location >= cfg.QUALITY["min_hours_per_location"]
    ].index
    df = rep.record("drop sparse locations",
                    df[df["location_id"].isin(dense)])

    df["location_id"] = df["location_id"].astype(int)
    df["count"] = df["count"].astype(int)
    rep.done()
    return df[["location_id", "recorded_at", "count",
               "direction_1", "direction_2"]]


# --------------------------------------------------------------------------
# Live per-minute counts
# --------------------------------------------------------------------------
def clean_live_counts(valid_ids: set[int]) -> pd.DataFrame:
    df = read_csv("live_counts", low_memory=False)
    rep = Report("live_counts", len(df))

    df["location_id"] = pd.to_numeric(df["location_id"], errors="coerce")
    df["count"] = pd.to_numeric(df["count"], errors="coerce")
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], errors="coerce",
                                       format="mixed", utc=True)

    df = rep.record("drop unparseable rows",
                    df.dropna(subset=["location_id", "count", "recorded_at"]))

    df["recorded_at"] = df["recorded_at"].dt.tz_convert(cfg.TZ)
    df = rep.record("keep CBD locations only",
                    df[df["location_id"].isin(valid_ids)])
    df = rep.record("drop negative counts", df[df["count"] >= 0])

    # Sum minutes into whole hours so these are comparable to the historical
    # hourly counts. Scoring raw per-minute values against an hourly
    # distribution would rate every location 'low' forever.
    #
    # Summing is EXACT, not an approximation. Verified against 371 overlapping
    # location-hours: the sum of live minutes equals the historical hourly
    # count in every coverage band (see src/diagnose_live.py). The feed emits
    # a row only when pedestrians pass, so absent minutes are quiet minutes.
    # No threshold and no scaling — both would corrupt correct data.
    df["hour_bucket"] = df["recorded_at"].dt.floor(
        "h", ambiguous=True, nonexistent="shift_forward")
    hourly = (df.groupby(["location_id", "hour_bucket"])
                .agg(count=("count", "sum"),
                     minutes_observed=("count", "size"))
                .reset_index()
                .rename(columns={"hour_bucket": "recorded_at"}))
    rep.record("aggregate minutes -> hours", hourly)

    # Descriptive only — this is how many minutes carried activity, not how
    # complete the hour is. Reported so the feed's behaviour stays visible.
    print("\n    minutes with activity per location-hour "
          "(descriptive, not a filter):")
    for label, lo, hi in [("1-9", 1, 9), ("10-19", 10, 19), ("20-29", 20, 29),
                          ("30-44", 30, 44), ("45-59", 45, 59), ("60", 60, 60)]:
        n = int(hourly["minutes_observed"].between(lo, hi).sum())
        pct = 100 * n / len(hourly) if len(hourly) else 0
        print(f"      {label:>6} min  {n:>7,} ({pct:5.1f}%) {'#' * int(pct / 2)}")
    print()

    hourly["location_id"] = hourly["location_id"].astype(int)
    hourly["count"] = hourly["count"].astype(int)
    rep.done()
    return hourly[["location_id", "recorded_at", "count", "minutes_observed"]]


# --------------------------------------------------------------------------
# Microclimate noise  (WIDE format — Noise is its own column)
# --------------------------------------------------------------------------
def clean_micro_noise() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (hourly noise readings, device locations)."""
    df = read_csv("micro_readings", low_memory=False)
    rep = Report("micro_readings", len(df))

    df["noise_db"] = pd.to_numeric(df["noise_db"], errors="coerce")
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], errors="coerce",
                                       format="mixed", utc=True)

    df = rep.record("drop missing device/time/noise",
                    df.dropna(subset=["device_id", "recorded_at", "noise_db"]))

    df["recorded_at"] = df["recorded_at"].dt.tz_convert(cfg.TZ)

    df = rep.record("drop implausible decibels",
                    df[df["noise_db"].between(cfg.QUALITY["min_db"],
                                              cfg.QUALITY["max_db"])])

    # Coordinates arrive as a single quoted "lat, lon" string. This is the only
    # source of device positions — micro_sensors.csv keys on Site_ID, which
    # does not join to Device_id, and describes retired hardware.
    coords = df["latlong"].astype(str).str.split(",", n=1, expand=True)
    df["latitude"] = pd.to_numeric(coords[0].str.strip(), errors="coerce")
    df["longitude"] = pd.to_numeric(coords[1].str.strip(), errors="coerce")
    df = rep.record("drop unparseable coordinates",
                    df.dropna(subset=["latitude", "longitude"]))

    devices = (df.groupby("device_id")
                 .agg(site_name=("site_name", "last"),
                      latitude=("latitude", "median"),
                      longitude=("longitude", "median"))
                 .reset_index())

    # Readings arrive roughly every 15 minutes. Average up to the hour so the
    # grain matches the pedestrian counts. Mean, not sum — decibels do not add.
    # ambiguous=True resolves the repeated hour at the end of daylight saving
    # (2:00 am on 5 April 2026 occurs twice in Melbourne) by taking the first,
    # DST, occurrence. Both readings fall in the same local hour and are
    # averaged together below, which is the sensible result for decibels.
    df["recorded_at"] = df["recorded_at"].dt.floor(
        "h", ambiguous=True, nonexistent="shift_forward")
    noise = (df.groupby(["device_id", "recorded_at"], as_index=False)["noise_db"]
               .mean())
    noise["noise_db"] = noise["noise_db"].round(2)
    rep.record("average to hourly", noise)

    rep.done()
    print(f"    {len(devices)} distinct devices")
    return noise, devices


# --------------------------------------------------------------------------
# Sensory-refuge candidates
# --------------------------------------------------------------------------
def clean_landmarks() -> pd.DataFrame:
    df = read_csv("landmarks")
    rep = Report("landmarks", len(df))

    df = rep.record("keep confirmed refuge sub-themes",
                    df[df["sub_theme"].isin(cfg.REFUGE_SUB_THEMES)])

    coords = df["latlong"].astype(str).str.split(",", n=1, expand=True)
    df["latitude"] = pd.to_numeric(coords[0].str.strip(), errors="coerce")
    df["longitude"] = pd.to_numeric(coords[1].str.strip(), errors="coerce")
    df = rep.record("drop unparseable coordinates",
                    df.dropna(subset=["latitude", "longitude"]))

    # Same CBD scope as the pedestrian sensors — a refuge outside the area
    # the app actually routes within isn't useful to recommend.
    b = cfg.CBD_BBOX
    in_cbd = (df["latitude"].between(b["lat_min"], b["lat_max"])
              & df["longitude"].between(b["lon_min"], b["lon_max"]))
    df = rep.record("restrict to CBD bounding box", df[in_cbd])

    df = rep.record("drop missing name", df.dropna(subset=["name"]))

    df = rep.record("deduplicate on name + coordinates",
                    df.drop_duplicates(subset=["name", "latitude", "longitude"]))

    rep.done()
    return df[["name", "sub_theme", "latitude", "longitude"]]


# --------------------------------------------------------------------------
def main() -> int:
    sensors = clean_ped_sensors()
    valid_ids = set(sensors["location_id"])

    counts = clean_ped_counts(valid_ids)
    live = clean_live_counts(valid_ids)
    noise, devices = clean_micro_noise()
    landmarks = clean_landmarks()

    sensors.to_parquet(cfg.INTERIM / "ped_sensors.parquet", index=False)
    counts.to_parquet(cfg.INTERIM / "ped_counts.parquet", index=False)
    live.to_parquet(cfg.INTERIM / "live_counts.parquet", index=False)
    noise.to_parquet(cfg.INTERIM / "micro_noise.parquet", index=False)
    devices.to_parquet(cfg.INTERIM / "micro_devices.parquet", index=False)
    landmarks.to_parquet(cfg.INTERIM / "landmarks.parquet", index=False)

    print("\n" + "=" * 58)
    print("SUMMARY")
    print("=" * 58)
    print(f"CBD pedestrian locations   {len(sensors):>10,}")
    print(f"Historical hourly records  {len(counts):>10,}")
    print(f"  covering                 {counts['recorded_at'].min():%Y-%m-%d} "
          f"to {counts['recorded_at'].max():%Y-%m-%d}")
    print(f"Live hourly records        {len(live):>10,}")
    print(f"  covering                 {live['recorded_at'].min():%Y-%m-%d %H:%M} "
          f"to {live['recorded_at'].max():%Y-%m-%d %H:%M}")
    print(f"Noise devices              {len(devices):>10,}")
    print(f"Noise hourly records       {len(noise):>10,}")
    print(f"  covering                 {noise['recorded_at'].min():%Y-%m-%d} "
          f"to {noise['recorded_at'].max():%Y-%m-%d}")
    print(f"Sensory refuge candidates  {len(landmarks):>10,}")
    print("=" * 58)
    print("Written to data/interim/. Next: transform.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())