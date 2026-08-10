"""
Step 4 — Build hour-of-day / day-of-week forecasts from history.

Reads   data/processed/sensory_score.parquet   (historical rows only)
Writes  data/processed/sensory_forecast.parquet

Seven months of data gives a strong hour-of-day and day-of-week signal but
cannot give seasonality (see CLAUDE.md's "What's next"). The model here is
therefore a climatology, not a learned model: the predicted composite score
for a future hour is the historical average composite score this location
has shown at that same hour-of-day and day-of-week, in Australia/Melbourne
local time. Same reason transform.py's scoring is a weighted sum rather
than a model — "why is this hour predicted busy" needs a one-sentence
answer.

Because it is climatology, not a real forward model, the forecast horizon
is deliberately short: one week ahead, the same repeating pattern the model
is built from. Predicting further out would imply confidence the model does
not have.

    python src/forecast.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg  # noqa: E402


def build_climatology(historical: pd.DataFrame) -> pd.DataFrame:
    """One row per (location, day-of-week, hour-of-day): mean historical score."""
    df = historical.copy()
    df["day_of_week"] = df["valid_from"].dt.dayofweek  # 0 = Monday
    df["hour_of_day"] = df["valid_from"].dt.hour

    climatology = (
        df.groupby(["location_id", "day_of_week", "hour_of_day"])
        .agg(predicted_composite=("composite_score", "mean"),
             n_observations=("composite_score", "size"))
        .reset_index()
    )

    n = climatology["n_observations"]
    print(f"\nClimatology built from {len(df):,} historical hourly scores")
    print(f"  {len(climatology):,} distinct (location, day-of-week, hour) cells")
    print("  observations per cell:")
    for q in (0.10, 0.25, 0.50, 0.75, 0.90):
        print(f"    p{int(q * 100):<3} {n.quantile(q):>6.1f}")
    return climatology


def build_horizon(locations: pd.Series) -> pd.DataFrame:
    """Grid of (location_id, target_dt) for the forecast window, next-hour on."""
    now_utc = pd.Timestamp.now(tz="UTC").ceil("h")
    horizon_hours = cfg.FORECAST["horizon_hours"]
    # Generated in UTC, then converted — tz_convert never raises on
    # ambiguous/nonexistent local times the way tz_localize can, so this
    # sidesteps DST edge cases entirely regardless of when the script runs.
    horizon = pd.date_range(now_utc, periods=horizon_hours, freq="h", tz="UTC")
    horizon_local = horizon.tz_convert(cfg.TZ)

    grid = pd.MultiIndex.from_product(
        [locations.unique(), horizon_local], names=["location_id", "target_dt"]
    ).to_frame(index=False)
    grid["day_of_week"] = grid["target_dt"].dt.dayofweek
    grid["hour_of_day"] = grid["target_dt"].dt.hour
    return grid


def main() -> int:
    scores = pd.read_parquet(cfg.PROCESSED / "sensory_score.parquet")
    historical = scores[scores["source"] == "historical"]

    climatology = build_climatology(historical)
    grid = build_horizon(historical["location_id"])

    forecast = grid.merge(
        climatology, on=["location_id", "day_of_week", "hour_of_day"], how="left"
    )

    # A (location, day-of-week, hour) cell can be empty if that location's
    # history has a gap that happens to cover every occurrence of that slot.
    # No history means no basis for a number — drop rather than guess.
    missing = forecast["predicted_composite"].isna()
    if missing.any():
        pct = 100 * missing.sum() / len(forecast)
        print(f"\nDropping {missing.sum():,} forecast rows with no historical "
              f"coverage for that day-of-week/hour ({pct:.1f}%)")
    forecast = forecast[~missing].copy()

    forecast["predicted_composite"] = forecast["predicted_composite"].round(4)

    bins = [-0.01, cfg.SCORING["moderate_at"], cfg.SCORING["high_at"], 1.01]
    labels = ["low", "moderate", "high"]
    forecast["predicted_load"] = pd.cut(
        forecast["predicted_composite"], bins=bins, labels=labels
    ).astype(str)

    # Confidence reflects how many historical weeks back this cell's average
    # is built from, not the model's general validity. min_confidence_n is
    # the observed median cell coverage (see printed quantiles above) —
    # cells at or above typical coverage are treated as full confidence.
    denom = cfg.FORECAST["min_confidence_n"]
    forecast["confidence"] = (forecast["n_observations"] / denom).clip(upper=1.0).round(4)

    forecast["generated_at"] = pd.Timestamp.now(tz=cfg.TZ)
    forecast["model_version"] = cfg.FORECAST["model_version"]

    out = forecast[["location_id", "target_dt", "generated_at", "predicted_composite",
                     "predicted_load", "confidence", "model_version"]]
    out.to_parquet(cfg.PROCESSED / "sensory_forecast.parquet", index=False)

    print("\n" + "=" * 58)
    print("OUTPUT")
    print("=" * 58)
    print(f"  sensory_forecast   {len(out):>10,} rows   "
          f"{len(out['location_id'].unique())} locations, "
          f"{cfg.FORECAST['horizon_hours']} hours ahead")
    print(f"  window             {out['target_dt'].min()} to {out['target_dt'].max()}")

    print("\nPredicted load distribution:")
    dist = out["predicted_load"].value_counts(normalize=True)
    for label in ("low", "moderate", "high"):
        print(f"  {label:<10} {100 * dist.get(label, 0):>5.1f}%")

    print("\nConfidence distribution:")
    for q in (0.10, 0.50, 0.90):
        print(f"  p{int(q * 100):<3} {out['confidence'].quantile(q):>6.2f}")

    # Face-validity check: same locations that scored busiest historically
    # should show up as predicted-busy for a typical weekday morning peak,
    # same idea as transform.py's highest/lowest mean-composite print.
    locations = pd.read_parquet(cfg.PROCESSED / "locations.parquet")
    weekday_am = out[(out["target_dt"].dt.dayofweek < 5)
                      & (out["target_dt"].dt.hour == 8)]
    if not weekday_am.empty:
        top = (weekday_am.merge(locations[["location_id", "location_name"]],
                                 on="location_id")
               .groupby("location_name")["predicted_composite"]
               .mean().sort_values(ascending=False).head(5))
        print("\nHighest predicted composite, weekday 8am:")
        for name, val in top.items():
            print(f"  {val:.3f}  {name}")

    print("\nWritten to data/processed/. Next: load.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
