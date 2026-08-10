"""
Step 2 — Wrangle cleaned data into the tables the database expects.

Reads  data/interim/    Writes  data/processed/

    locations.parquet        one row per pedestrian sensor location
    sensors.parquet          sensor devices sited at those locations
    sensor_readings.parquet  hourly observations, long format
    sensory_score.parquet    hourly crowd / noise / composite indices

The scoring is a weighted sum, not a learned model, so that "why is this
street rated high?" has a one-sentence answer.

    crowd_index  percentile of this hourly count within the HISTORICAL CBD
                 distribution. 0.0 = quietest hour observed, 1.0 = busiest.
    noise_index  decibels scaled linearly between quiet_db and loud_db.
    composite    0.70 * crowd + 0.30 * noise, or crowd alone where no noise
                 device is in range (data_status = 'partial').

Live readings are graded against the SAME historical distribution the
thresholds came from. That is what lets the app say a street is busy right now
relative to what it normally does, rather than relative to itself.

    python src/transform.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg  # noqa: E402

EARTH_RADIUS_M = 6_371_000


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres. Accepts arrays."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


# --------------------------------------------------------------------------
# Noise device matching
# --------------------------------------------------------------------------
def match_noise_devices(locations: pd.DataFrame,
                        devices: pd.DataFrame) -> pd.DataFrame:
    """
    Attach the nearest noise device to each location, within the radius only.

    Ten devices serve 113 locations, so most locations will have NO match.
    That is the honest outcome. Extrapolating one microphone across half the
    CBD would produce a confident number with nothing behind it.
    """
    radius = cfg.SCORING["noise_match_radius_m"]
    rows = []
    for _, loc in locations.iterrows():
        d = haversine_m(loc["latitude"], loc["longitude"],
                        devices["latitude"].values, devices["longitude"].values)
        i = int(np.argmin(d))
        dist = float(d[i])
        rows.append({
            "location_id": loc["location_id"],
            "device_id": devices.iloc[i]["device_id"] if dist <= radius else None,
            "nearest_distance_m": round(dist, 1),
        })
    match = pd.DataFrame(rows)

    matched = int(match["device_id"].notna().sum())
    print(f"\nNoise device matching (radius {radius} m)")
    print(f"  locations with a device in range   {matched:>4} / {len(match)}"
          f"  ({100 * matched / len(match):.1f}%)")
    print(f"  median distance to nearest device  "
          f"{match['nearest_distance_m'].median():>7.0f} m")

    # Show what a wider radius would buy, so the threshold is a choice made
    # against evidence rather than a default left untouched.
    print("  coverage at other radii:")
    for r in (200, 300, 400, 500, 750, 1000):
        n = int((match["nearest_distance_m"] <= r).sum())
        print(f"    {r:>5} m  {n:>4} locations ({100 * n / len(match):5.1f}%)"
              f"  {'#' * int(40 * n / len(match))}")
    return match


# --------------------------------------------------------------------------
# Crowd index
# --------------------------------------------------------------------------
def build_crowd_scorer(historical_counts: np.ndarray):
    """
    Return a function mapping a raw hourly count to its percentile within the
    historical CBD distribution.

    Built once from history and reused for live readings, so both are measured
    with the same ruler.
    """
    reference = np.sort(historical_counts)
    n = len(reference)

    def score(values) -> np.ndarray:
        return np.searchsorted(reference, np.asarray(values),
                               side="right") / n

    print(f"\nCrowd distribution built from {n:,} historical hourly counts")
    for q in (0.25, 0.50, 0.75, 0.90, 0.99):
        print(f"  p{int(q * 100):<3} {np.quantile(reference, q):>10,.0f} "
              f"people/hour")
    return score


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
def score_counts(counts: pd.DataFrame, noise: pd.DataFrame,
                 match: pd.DataFrame, crowd_score, source: str) -> pd.DataFrame:
    df = counts[["location_id", "recorded_at", "count"]].copy()
    df["crowd_index"] = crowd_score(df["count"].values).round(4)

    linked = match.dropna(subset=["device_id"])[["location_id", "device_id"]]
    df = df.merge(linked, on="location_id", how="left")
    df = df.merge(noise, on=["device_id", "recorded_at"], how="left")

    quiet, loud = cfg.SCORING["quiet_db"], cfg.SCORING["loud_db"]
    df["noise_index"] = (((df["noise_db"] - quiet) / (loud - quiet))
                         .clip(0, 1).round(4))

    has_noise = df["noise_index"].notna()
    w_c, w_n = cfg.SCORING["w_crowd"], cfg.SCORING["w_noise"]
    df["composite_score"] = np.where(
        has_noise,
        w_c * df["crowd_index"] + w_n * df["noise_index"].fillna(0),
        df["crowd_index"],
    ).round(4)

    # 'partial' means the score is crowd-only because no microphone covers
    # this location. It is what drives the frontend's "Sensory Data
    # Unavailable" explanation, so the user knows what the rating rests on.
    df["data_status"] = np.where(has_noise, "available", "partial")

    df["sensory_load"] = pd.cut(
        df["composite_score"],
        bins=[-0.01, cfg.SCORING["moderate_at"], cfg.SCORING["high_at"], 1.01],
        labels=["low", "moderate", "high"],
    ).astype(str)

    df["source"] = source

    return (df[["location_id", "recorded_at", "crowd_index", "noise_index",
                "composite_score", "sensory_load", "data_status", "source"]]
            .rename(columns={"recorded_at": "valid_from"}))


# --------------------------------------------------------------------------
def main() -> int:
    sensors = pd.read_parquet(cfg.INTERIM / "ped_sensors.parquet")
    counts = pd.read_parquet(cfg.INTERIM / "ped_counts.parquet")
    live = pd.read_parquet(cfg.INTERIM / "live_counts.parquet")
    noise = pd.read_parquet(cfg.INTERIM / "micro_noise.parquet")
    devices = pd.read_parquet(cfg.INTERIM / "micro_devices.parquet")
    landmarks = pd.read_parquet(cfg.INTERIM / "landmarks.parquet")

    match = match_noise_devices(sensors, devices)
    crowd_score = build_crowd_scorer(counts["count"].values)

    # ---- LOCATIONS -------------------------------------------------------
    # Pedestrian sensor points: busy-by-definition count locations, not
    # calm ones, so is_refuge is always False here.
    locations = pd.DataFrame({
        "location_id": sensors["location_id"].astype(int),
        "location_name": sensors["description"].fillna(sensors["sensor_name"]),
        "location_type": "pedestrian_sensor",
        "latitude": sensors["latitude"],
        "longitude": sensors["longitude"],
        "is_refuge": False,
    })

    # Sensory refuges: separate rows sourced from landmarks.csv (see
    # REFUGE_SUB_THEMES in config.py), not a flag on the sensor points
    # above. IDs start at REFUGE_ID_OFFSET so they never collide with a
    # real pedestrian sensor's location_id.
    refuges = pd.DataFrame({
        "location_id": cfg.REFUGE_ID_OFFSET + np.arange(len(landmarks)),
        "location_name": landmarks["name"],
        "location_type": "sensory_refuge",
        "latitude": landmarks["latitude"],
        "longitude": landmarks["longitude"],
        "is_refuge": True,
    })
    locations = pd.concat([locations, refuges], ignore_index=True)

    # ---- SENSORS ---------------------------------------------------------
    sensor_rows = pd.DataFrame({
        "sensor_id": sensors["location_id"].astype(int),
        "location_id": sensors["location_id"].astype(int),
        "sensor_type": "pedestrian_counter",
        "status": sensors["status"].fillna("unknown"),
    })

    # ---- SENSOR_READINGS -------------------------------------------------
    ped_readings = pd.DataFrame({
        "sensor_id": counts["location_id"],
        "recorded_at": counts["recorded_at"],
        "reading_type": "pedestrian_count",
        "reading_value": counts["count"].astype(float),
    })
    linked = match.dropna(subset=["device_id"])[["location_id", "device_id"]]
    noise_readings = (noise.merge(linked, on="device_id", how="inner")
                           .rename(columns={"location_id": "sensor_id",
                                            "noise_db": "reading_value"})
                           .assign(reading_type="noise_db"))
    readings = pd.concat(
        [ped_readings,
         noise_readings[["sensor_id", "recorded_at", "reading_type",
                         "reading_value"]]],
        ignore_index=True)

    # ---- SENSORY_SCORE ---------------------------------------------------
    hist_scores = score_counts(counts, noise, match, crowd_score, "historical")
    live_scores = score_counts(live, noise, match, crowd_score, "live")

    # The two files overlap on 7-9 August. Live wins those hours: it is the
    # more recent observation of the same reality.
    scores = pd.concat([live_scores, hist_scores], ignore_index=True)
    before = len(scores)
    scores = scores.drop_duplicates(subset=["location_id", "valid_from"],
                                    keep="first")
    print(f"\nOverlap resolved in favour of live: "
          f"{before - len(scores):,} historical rows superseded")

    outputs = [("locations", locations), ("sensors", sensor_rows),
               ("sensor_readings", readings), ("sensory_score", scores)]
    for name, frame in outputs:
        frame.to_parquet(cfg.PROCESSED / f"{name}.parquet", index=False)

    print("\n" + "=" * 58)
    print("OUTPUT")
    print("=" * 58)
    for name, frame in outputs:
        size = (cfg.PROCESSED / f"{name}.parquet").stat().st_size / 1e6
        print(f"  {name:<18} {len(frame):>10,} rows   {size:>7.1f} MB")

    n_refuges = int((locations["is_refuge"]).sum())
    print(f"\n  of which sensory refuges  {n_refuges:>4} "
          f"({100 * n_refuges / len(locations):.1f}% of locations)")

    print("\nSensory load distribution:")
    dist = scores["sensory_load"].value_counts(normalize=True)
    for label in ("low", "moderate", "high"):
        print(f"  {label:<10} {100 * dist.get(label, 0):>5.1f}%")

    print("\nData status:")
    for label, n in scores["data_status"].value_counts().items():
        print(f"  {label:<12} {n:>10,}  ({100 * n / len(scores):.1f}%)")

    print("\nHighest mean composite score:")
    top = (scores.merge(locations[["location_id", "location_name"]],
                        on="location_id")
                 .groupby("location_name")["composite_score"]
                 .mean().sort_values(ascending=False).head(5))
    for name, val in top.items():
        print(f"  {val:.3f}  {name}")

    print("\nLowest mean composite score:")
    bottom = (scores.merge(locations[["location_id", "location_name"]],
                           on="location_id")
                    .groupby("location_name")["composite_score"]
                    .mean().sort_values().head(5))
    for name, val in bottom.items():
        print(f"  {val:.3f}  {name}")

    check_method_bias(scores)

    print("\nWritten to data/processed/. Next: load.py")
    return 0


def check_method_bias(scores: pd.DataFrame) -> None:
    """
    Two scoring methods coexist: composite (crowd + noise) where a device is
    in range, crowd-only everywhere else. Both produce a 0-1 number and both
    feed the same low/moderate/high thresholds.

    If the noise term shifts scores systematically, then having a microphone
    nearby would change a location's rating regardless of how busy or loud it
    actually is — data_status would be influencing the verdict instead of
    merely describing confidence.

    Tested on the rows that HAVE noise, comparing their composite against what
    the same rows would have scored crowd-only. Same locations, same crowd
    data, method as the only difference.
    """
    print("\n" + "=" * 58)
    print("METHOD BIAS CHECK")
    print("=" * 58)

    avail = scores[scores["data_status"] == "available"]
    if avail.empty:
        print("  no rows with noise — check not applicable")
        return

    crowd_only = avail["crowd_index"]
    composite = avail["composite_score"]
    shift = (composite - crowd_only).mean()

    print(f"  rows with noise                {len(avail):>10,}")
    print(f"  mean crowd-only score          {crowd_only.mean():>10.4f}")
    print(f"  mean composite score           {composite.mean():>10.4f}")
    print(f"  mean shift from noise term     {shift:>+10.4f}")

    # The number that actually matters: how often does adding noise move a row
    # across a threshold and change what the user is shown?
    bins = [-0.01, cfg.SCORING["moderate_at"], cfg.SCORING["high_at"], 1.01]
    labels = ["low", "moderate", "high"]
    as_crowd = pd.cut(crowd_only, bins=bins, labels=labels).astype(str)
    flipped = (as_crowd != avail["sensory_load"]).mean()
    print(f"  rows whose rating changes      {100 * flipped:>9.1f}%")

    up = (composite > crowd_only).mean()
    print(f"  rows pushed UP by noise        {100 * up:>9.1f}%")

    print()
    if abs(shift) < 0.02:
        print("  -> Noise is close to score-neutral on average. The two methods")
        print("     are comparable and data_status describes confidence only.")
    elif shift > 0:
        print("  -> Noise raises scores on average. Locations WITH a microphone")
        print("     will tend to rate higher than those without, independent of")
        print("     how busy they are. Consider centring noise_index on its")
        print("     median so it modulates rather than inflates.")
    else:
        print("  -> Noise lowers scores on average, so covered locations tend to")
        print("     look calmer than uncovered ones for method reasons alone.")
        print("     Consider centring noise_index on its median.")


if __name__ == "__main__":
    raise SystemExit(main())