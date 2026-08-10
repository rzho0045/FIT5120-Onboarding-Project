"""
Step 3 — Load processed tables into the hosted database.

Two properties matter:

  Idempotent — re-running inserts nothing new. Every table has a natural
  unique key and loading goes through ON CONFLICT DO NOTHING, so a run that
  dies halfway can simply be run again.

  Ordered — parents before children. locations, then sensors, then the tables
  referencing them. Foreign keys enforce this anyway; correct ordering just
  means no errors instead of many.

Bulk rows go in by COPY into an UNLOGGED staging table, then move across in a
single INSERT. COPY is far faster than row-by-row inserts but cannot express
ON CONFLICT; staging buys both speed and idempotency.

    $env:DATABASE_URL = "postgresql://..."
    python src/load.py --schema     # first run: create tables, then load
    python src/load.py              # subsequent runs
    python src/load.py --verify     # counts and sanity checks only
"""

import argparse
import io
import os
import sys
import time
from pathlib import Path

import pandas as pd
import psycopg
from psycopg import sql
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg  # noqa: E402

load_dotenv(cfg.ROOT / ".env")

# (table, parquet file, conflict target) in dependency order
LOAD_PLAN = [
    ("locations", "locations.parquet", "location_id"),
    ("sensors", "sensors.parquet", "sensor_id"),
    ("sensor_readings", "sensor_readings.parquet",
     "sensor_id, recorded_at, reading_type"),
    ("sensory_score", "sensory_score.parquet", "location_id, valid_from"),
    ("sensory_forecast", "sensory_forecast.parquet",
     "location_id, target_dt"),
]

CHUNK = 20_000
MAX_RETRIES = 3


def get_conn() -> psycopg.Connection:
    url = os.environ.get(cfg.DB_URL_ENV)
    if not url:
        raise SystemExit(
            f"{cfg.DB_URL_ENV} is not set.\n\n"
            f"In PowerShell:\n"
            f'  $env:{cfg.DB_URL_ENV} = "postgresql://postgres.xxx:pw@'
            f'aws-0-ap-southeast-2.pooler.supabase.com:6543/postgres"\n\n'
            f"Use the POOLED string on port 6543 — the direct connection "
            f"requires IPv6 and will fail on most home networks."
        )
    try:
        return psycopg.connect(url, autocommit=False, connect_timeout=30)
    except psycopg.OperationalError as exc:
        raise SystemExit(
            f"Could not connect: {exc}\n\n"
            f"Check: password correct, project not paused, port 6543 not 5432."
        )


def apply_schema(conn: psycopg.Connection) -> None:
    ddl_path = cfg.ROOT / "sql" / "01_schema.sql"
    if not ddl_path.exists():
        raise SystemExit(f"Missing {ddl_path}")
    with conn.cursor() as cur:
        cur.execute(ddl_path.read_text())
    conn.commit()
    print("Schema applied.\n")


def load_batch(conn: psycopg.Connection, table: str, staging: str,
               chunk: pd.DataFrame, columns: list[str], conflict: str) -> int:
    """COPY one chunk into staging, move it across, commit. Returns inserted."""
    with conn.cursor() as cur:
        # LIKE without INCLUDING GENERATED means the locations geom column
        # arrives as a plain column here; we never write to it, and the real
        # table computes it on insert.
        cur.execute(
            sql.SQL("CREATE UNLOGGED TABLE IF NOT EXISTS {stg} "
                    "(LIKE {tgt} INCLUDING DEFAULTS)").format(
                stg=sql.Identifier(staging), tgt=sql.Identifier(table)))
        cur.execute(sql.SQL("TRUNCATE {}").format(sql.Identifier(staging)))

        buf = io.StringIO()
        chunk.to_csv(buf, index=False, header=False, na_rep="")
        copy_stmt = sql.SQL(
            "COPY {stg} ({cols}) FROM STDIN WITH (FORMAT CSV, NULL '')"
        ).format(stg=sql.Identifier(staging),
                 cols=sql.SQL(", ").join(map(sql.Identifier, columns)))
        with cur.copy(copy_stmt) as copy:
            copy.write(buf.getvalue())

        cur.execute(
            sql.SQL("INSERT INTO {tgt} ({cols}) SELECT {cols} FROM {stg} "
                    "ON CONFLICT ({conflict}) DO NOTHING").format(
                tgt=sql.Identifier(table), stg=sql.Identifier(staging),
                cols=sql.SQL(", ").join(map(sql.Identifier, columns)),
                conflict=sql.SQL(conflict)))
        inserted = cur.rowcount
    conn.commit()
    return inserted


def demo_slice(table: str, df: pd.DataFrame) -> pd.DataFrame:
    """Keep a compact, functional dataset for small demo deployments."""
    if table == "sensor_readings":
        return (df.sort_values("recorded_at")
                .groupby(["sensor_id", "reading_type"], as_index=False,
                         group_keys=False)
                .tail(24)
                .reset_index(drop=True))
    if table == "sensory_score":
        return (df.sort_values("valid_from")
                .groupby("location_id", as_index=False, group_keys=False)
                .tail(168)
                .reset_index(drop=True))
    return df


def load_table(conn: psycopg.Connection, table: str, filename: str,
               conflict: str, demo: bool = False) -> psycopg.Connection:
    """
    Load one table in independently committed batches.

    Batching matters on a shared pooler: a single COPY of several hundred
    thousand rows exceeds what the transaction pooler will hold open and the
    connection gets dropped. Each batch here is its own transaction, so a drop
    costs one batch rather than the whole table — and because inserts go
    through ON CONFLICT DO NOTHING, simply re-running resumes where it stopped.

    Returns the connection, which may be a new one after a reconnect.
    """
    path = cfg.PROCESSED / filename
    if not path.exists():
        print(f"  {table:<18} SKIP — {filename} not found")
        return conn

    df = pd.read_parquet(path)
    if demo:
        df = demo_slice(table, df)
    if df.empty:
        print(f"  {table:<18} SKIP — empty")
        return conn

    columns = list(df.columns)
    staging = f"_stg_{table}"
    inserted = existing = 0
    batches = range(0, len(df), CHUNK)

    # Forecasts are a rolling seven-day product, not historical observations.
    # Remove targets that fell outside the newly generated window so a daily
    # rerun replaces the horizon instead of accumulating stale hours forever.
    if table == "sensory_forecast":
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM sensory_forecast WHERE target_dt < %s OR target_dt > %s",
                (df["target_dt"].min(), df["target_dt"].max()),
            )
        conn.commit()

    for start in batches:
        chunk = df.iloc[start:start + CHUNK]

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                n = load_batch(conn, table, staging, chunk, columns, conflict)
                inserted += n
                existing += len(chunk) - n
                break
            except (psycopg.OperationalError, psycopg.InterfaceError) as exc:
                # Pooler dropped us. Reconnect and retry this batch only;
                # everything already committed stays committed.
                if attempt == MAX_RETRIES:
                    print(f"\n  {table}: giving up on rows "
                          f"{start:,}-{start + len(chunk):,} after "
                          f"{MAX_RETRIES} attempts: {exc}")
                    print(f"  Re-run the script to resume — already loaded "
                          f"rows will be skipped.")
                    raise SystemExit(1)
                print(f"\n  connection lost, reconnecting "
                      f"(attempt {attempt + 1}/{MAX_RETRIES})...")
                try:
                    conn.close()
                except Exception:
                    pass
                time.sleep(2 * attempt)
                conn = get_conn()

        done = min(start + CHUNK, len(df))
        pct = 100 * done / len(df)
        print(f"\r  {table:<18} {done:>10,}/{len(df):,}  ({pct:5.1f}%)",
              end="", flush=True)

    with conn.cursor() as cur:
        cur.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(
            sql.Identifier(staging)))
    conn.commit()

    suffix = f", {existing:,} already present" if existing else ""
    print(f"\r  {table:<18} {inserted:>10,} inserted{suffix}" + " " * 20)
    return conn


def verify(conn: psycopg.Connection) -> None:
    print("\n" + "=" * 58)
    print("VERIFICATION")
    print("=" * 58)

    with conn.cursor() as cur:
        for table, _, _ in LOAD_PLAN:
            cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(
                sql.Identifier(table)))
            print(f"  {table:<18} {cur.fetchone()[0]:>12,} rows")

        cur.execute("""
            SELECT sensory_load, COUNT(*),
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)
            FROM sensory_score GROUP BY sensory_load
            ORDER BY CASE sensory_load WHEN 'low' THEN 1
                                       WHEN 'moderate' THEN 2 ELSE 3 END
        """)
        print("\n  sensory_load:")
        for load, n, pct in cur.fetchall():
            print(f"    {load:<10} {n:>10,}  ({pct}%)")

        cur.execute("""
            SELECT data_status, COUNT(*) FROM sensory_score
            GROUP BY data_status ORDER BY 2 DESC
        """)
        print("\n  data_status:")
        for status, n in cur.fetchall():
            print(f"    {status:<12} {n:>10,}")

        # Spatial check — proves PostGIS is live and the geometry generated.
        cur.execute("""
            SELECT COUNT(*) FROM locations WHERE geom IS NOT NULL
        """)
        print(f"\n  locations with geometry  {cur.fetchone()[0]:>10,}")

        cur.execute("""
            SELECT l.location_name,
                   ROUND(AVG(s.composite_score), 3) AS mean_score
            FROM sensory_score s
            JOIN locations l ON l.location_id = s.location_id
            GROUP BY l.location_name
            ORDER BY mean_score DESC LIMIT 3
        """)
        print("\n  busiest by mean composite (from the database):")
        for name, score in cur.fetchall():
            print(f"    {score}  {name}")

        # A query the API will actually make: what is near Flinders Street,
        # and how does it rate right now. Confirms the spatial index works.
        cur.execute("""
            SELECT l.location_name,
                   ROUND(ST_Distance(l.geom,
                       ST_SetSRID(ST_MakePoint(144.9671, -37.8183),
                                  4326)::geography)::numeric) AS metres
            FROM locations l
            ORDER BY l.geom <-> ST_SetSRID(
                ST_MakePoint(144.9671, -37.8183), 4326)::geography
            LIMIT 3
        """)
        print("\n  nearest locations to Flinders Street Station:")
        for name, metres in cur.fetchall():
            print(f"    {int(metres):>5} m  {name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--schema", action="store_true",
                        help="create tables before loading")
    parser.add_argument("--verify", action="store_true",
                        help="run checks only, load nothing")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="load a compact recent window suitable for small hosted volumes",
    )
    args = parser.parse_args()

    with get_conn() as conn:
        print("Connected.\n")
        if args.schema:
            apply_schema(conn)
        if not args.verify:
            print("Loading:")
            for table, filename, conflict in LOAD_PLAN:
                conn = load_table(conn, table, filename, conflict, args.demo)
        verify(conn)

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
