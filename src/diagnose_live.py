"""
Diagnostic — decide how live per-minute counts should be aggregated.

Reads only. Writes nothing. Safe to run repeatedly.

The question: when a location-hour contains 12 minute-rows instead of 60, are
the other 48 minutes MISSING (so the sum understates and must be scaled up), or
were they ZERO (so the sum is already correct and scaling would inflate it)?

Getting this backwards matters. If missing minutes are really quiet minutes,
scaling inflates exactly the calm streets Freddy is trying to find — the worst
direction for this application to be wrong in.

Three independent tests, all from data already on disk:

  TEST 1  Do zero-count rows exist at all?
          If the feed never emits a 0, absent rows are almost certainly zeros.

  TEST 2  Does sparse coverage cluster at quiet times of day?
          Missing minutes concentrated at 3am point to no-pedestrians rather
          than a broken feed.

  TEST 3  Where the historical and live files overlap, does summing agree?
          This is the decisive one: the same location-hour appears in both.

    python src/diagnose_live.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg  # noqa: E402


def load_raw_live() -> pd.DataFrame:
    """Raw minute rows — before any aggregation, so zeros are still visible."""
    path = cfg.RAW / cfg.SOURCE_FILES["live_counts"]["file"]
    df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    mapping = cfg.COLUMNS["live_counts"]
    df = df.rename(columns={v: k for k, v in mapping.items()})

    df["location_id"] = pd.to_numeric(df["location_id"], errors="coerce")
    df["count"] = pd.to_numeric(df["count"], errors="coerce")
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], errors="coerce",
                                       format="mixed", utc=True)
    df = df.dropna(subset=["location_id", "count", "recorded_at"])
    df["recorded_at"] = df["recorded_at"].dt.tz_convert(cfg.TZ)
    df["location_id"] = df["location_id"].astype(int)
    return df


def test_1_zeros(live: pd.DataFrame) -> str:
    print("=" * 66)
    print("TEST 1 — Does the feed ever report zero?")
    print("=" * 66)

    zeros = int((live["count"] == 0).sum())
    pct = 100 * zeros / len(live)
    print(f"  minute rows            {len(live):>10,}")
    print(f"  rows with count == 0   {zeros:>10,}  ({pct:.2f}%)")

    lows = live["count"].le(2).sum()
    print(f"  rows with count <= 2   {lows:>10,}  "
          f"({100 * lows / len(live):.2f}%)")

    if zeros == 0:
        print("\n  -> The feed NEVER emits a zero. Strong evidence that absent")
        print("     minutes are quiet minutes, not lost data. Favours SUMMING.")
        return "sum"
    if pct > 5:
        print("\n  -> Zeros are emitted routinely, so an absent row genuinely")
        print("     means no reading arrived. Favours SCALING.")
        return "scale"
    print("\n  -> Zeros exist but are rare. Inconclusive on its own.")
    return "unclear"


def test_2_time_of_day(live: pd.DataFrame) -> str:
    print("\n" + "=" * 66)
    print("TEST 2 — Does sparse coverage cluster at quiet hours?")
    print("=" * 66)

    live = live.copy()
    live["hour_bucket"] = live["recorded_at"].dt.floor(
        "h", ambiguous=True, nonexistent="shift_forward")
    per_hour = (live.groupby(["location_id", "hour_bucket"])
                    .agg(minutes=("count", "size"), total=("count", "sum"))
                    .reset_index())
    per_hour["hour"] = per_hour["hour_bucket"].dt.hour

    summary = (per_hour.groupby("hour")
                       .agg(median_minutes=("minutes", "median"),
                            median_total=("total", "median"),
                            n=("minutes", "size"))
                       .reset_index())

    print(f"  {'hour':>5} {'median mins':>12} {'median count':>13} {'n':>6}")
    for _, r in summary.iterrows():
        bar = "#" * int(r["median_minutes"] / 2)
        print(f"  {int(r['hour']):>5} {r['median_minutes']:>12.0f} "
              f"{r['median_total']:>13.0f} {int(r['n']):>6}  {bar}")

    quiet = summary[summary["hour"].isin([0, 1, 2, 3, 4, 5])]["median_minutes"].median()
    busy = summary[summary["hour"].isin([8, 9, 12, 13, 17, 18])]["median_minutes"].median()
    print(f"\n  median minutes overnight (00-05): {quiet:.0f}")
    print(f"  median minutes peak      (08-18): {busy:.0f}")

    if pd.notna(quiet) and pd.notna(busy) and busy > 0:
        if quiet < busy * 0.6:
            print("\n  -> Coverage tracks pedestrian activity: sparse at night,")
            print("     dense at peak. Consistent with rows only being emitted")
            print("     when people pass. Favours SUMMING.")
            return "sum"
        print("\n  -> Coverage is broadly flat across the day, so sparseness is")
        print("     not explained by quiet hours. Favours SCALING.")
        return "scale"
    return "unclear"


def test_3_overlap(live: pd.DataFrame) -> str:
    print("\n" + "=" * 66)
    print("TEST 3 — Where both files cover the same hour, do they agree?")
    print("=" * 66)

    hist_path = cfg.INTERIM / "ped_counts.parquet"
    if not hist_path.exists():
        print("  ped_counts.parquet not found — run clean.py first.")
        return "unclear"

    hist = pd.read_parquet(hist_path)[["location_id", "recorded_at", "count"]]
    hist = hist.rename(columns={"count": "hist_count"})

    live = live.copy()
    live["recorded_at"] = live["recorded_at"].dt.floor(
        "h", ambiguous=True, nonexistent="shift_forward")
    agg = (live.groupby(["location_id", "recorded_at"])
               .agg(live_sum=("count", "sum"), minutes=("count", "size"))
               .reset_index())

    merged = agg.merge(hist, on=["location_id", "recorded_at"], how="inner")
    print(f"  overlapping location-hours: {len(merged):,}")

    if merged.empty:
        print("\n  -> No overlap between the two files, so this test cannot run.")
        print("     Rely on tests 1 and 2.")
        return "unclear"

    merged = merged[merged["hist_count"] > 0]
    merged["ratio"] = merged["live_sum"] / merged["hist_count"]
    merged["coverage"] = merged["minutes"] / 60

    print(f"  usable (historical count > 0): {len(merged):,}")
    print(f"\n  ratio of live sum to historical hourly count:")
    print(f"    median {merged['ratio'].median():.3f}   "
          f"mean {merged['ratio'].mean():.3f}")

    print(f"\n  {'minutes':>12} {'n':>6} {'median ratio':>13} "
          f"{'coverage':>10}  interpretation")
    for label, lo, hi in [("1-9", 1, 9), ("10-19", 10, 19), ("20-29", 20, 29),
                          ("30-44", 30, 44), ("45-59", 45, 59), ("60", 60, 60)]:
        band = merged[merged["minutes"].between(lo, hi)]
        if band.empty:
            continue
        ratio = band["ratio"].median()
        coverage = band["coverage"].median()
        # If ratio tracks coverage, the sum understates in proportion to the
        # minutes missing -> scaling is correct.
        # If ratio stays near 1.0 regardless of coverage, summing is correct.
        note = "tracks coverage" if abs(ratio - coverage) < 0.15 else ""
        if abs(ratio - 1.0) < 0.15:
            note = "already complete"
        print(f"  {label:>12} {len(band):>6} {ratio:>13.3f} "
              f"{coverage:>10.3f}  {note}")

    low = merged[merged["minutes"] < 20]
    high = merged[merged["minutes"] >= 45]
    if low.empty or high.empty:
        print("\n  -> Not enough spread in coverage to compare bands.")
        return "unclear"

    low_ratio = low["ratio"].median()
    high_ratio = high["ratio"].median()
    print(f"\n  sparse hours  (<20 min) median ratio: {low_ratio:.3f}")
    print(f"  dense hours  (>=45 min) median ratio: {high_ratio:.3f}")

    if abs(low_ratio - high_ratio) < 0.15:
        print("\n  -> Ratio is stable regardless of how many minutes were")
        print("     observed. The sum is already the full hourly total.")
        print("     CONCLUSION: SUM. Do not scale.")
        return "sum"
    if low_ratio < high_ratio * 0.7:
        print("\n  -> Sparse hours undercount in proportion to their coverage.")
        print("     CONCLUSION: SCALE by 60 / minutes_observed.")
        return "scale"
    print("\n  -> Mixed signal. Inspect the bands above by hand.")
    return "unclear"


def main() -> int:
    live = load_raw_live()
    verdicts = [test_1_zeros(live), test_2_time_of_day(live), test_3_overlap(live)]

    print("\n" + "=" * 66)
    print("VERDICT")
    print("=" * 66)
    for name, v in zip(["zeros", "time-of-day", "overlap"], verdicts):
        print(f"  {name:<14} {v}")

    sums = verdicts.count("sum")
    scales = verdicts.count("scale")
    print()
    if verdicts[2] != "unclear":
        print(f"  Test 3 is the decisive one: {verdicts[2].upper()}")
    elif sums > scales:
        print("  Weight of evidence: SUM")
    elif scales > sums:
        print("  Weight of evidence: SCALE")
    else:
        print("  Inconclusive — do not change the aggregation without more data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
