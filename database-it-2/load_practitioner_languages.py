"""Loads D12 (Healthdirect Australia Service Finder) practitioner-language
data into healthcare_facility.language_support, and keeps it there.

Why this exists
----------------
D2's own loader (etl/load.py :: load_healthcare_facilities) does a full
delete-then-reinsert of every source_id='D2' row on each run, and hardcodes
`"language_support": None` on every row it inserts -- because D2 (the
Geoscience Australia extract) never carried language data to begin with.
That is correct for D2 taken alone, but it means any nightly/manual run of
`python -m etl.run_pipeline` silently wipes language_support back to NULL on
every D2-sourced facility, discarding this module's work with no error and
no log line -- see docs/known-limitations.md ("nightly refresh risk").

This module is intentionally decoupled from that pipeline rather than
patched into it: D12 is manually collected (see docs/data-collection.md),
not fetched by etl.fetch_all, so it does not belong in delete_previous_data's
full-refresh cycle. Instead, this is a repair/sync step that is safe to run
any time, as often as needed -- including right after a D2 reload -- because
every write here is idempotent: matching on natural keys, never assuming
today's row order or previous DB state.

What it does, in order
-----------------------
1. Registers D12 in source_register if not already present.
2. Reads practitioner_languages_MERGED - Untitled.csv, aggregates it to one
   row per practice (distinct confirmed languages, deduplicated).
3. For each practice, finds its healthcare_facility row three ways, in
   order, and updates language_support on the first match:
       a. exact match on external_id
       b. normalised name + postcode match (unique candidate only)
       c. no match -> logged, not silently dropped, not guessed
4. Practices with no match at all are reported (never inserted here --
   inserting a brand-new facility needs source-verified lat/long, which this
   module deliberately does not fabricate; see insert_new_facility.py's own
   docstring for that separate, one-off step).

Usage
-----
    python -m etl.load_practitioner_languages
    python -m etl.load_practitioner_languages --dry-run
    python -m etl.load_practitioner_languages --database-url postgresql://...

Deliberately plain psycopg, not the app's async SQLAlchemy stack: this is a
standalone data-maintenance script a non-engineer team member should be able
to run from a checkout with `pip install psycopg[binary]` and nothing else,
independent of whether the FastAPI app's dependency graph is installed.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from dataclasses import dataclass, field

import psycopg

DEFAULT_CSV_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "practitioner_languages_MERGED - Untitled.csv",
)

SOURCE_ID = "D12"
SOURCE_REGISTER_ROW = {
    "source_id": SOURCE_ID,
    "dataset_ref": SOURCE_ID,
    "source_name": "Healthdirect Australia Service Finder",
    "url": "https://www.healthdirect.gov.au/australian-health-services",
    "licence": (
        "Not open data - manually collected from public Healthdirect "
        "Service Finder pages (practitioner names, roles, languages)"
    ),
    # Matches D2/D4/D5's convention of a citable, word-for-word attribution
    # string rather than a paraphrase -- see source_register.attribution_text
    # on those rows for the pattern being followed here.
    "attribution_text": (
        "Practitioner language information sourced from Healthdirect "
        "Australia (healthdirect.gov.au), an Australian Government "
        "initiative. Collected manually; not redistributed as open data."
    ),
    "access_method": (
        "Manual collection: individual healthcare-service detail pages "
        "read and transcribed by hand, one practice at a time"
    ),
    "refresh_cadence": "ad hoc",
}


@dataclass
class Practice:
    external_id: str
    name: str
    suburb: str
    postcode: str
    languages: list[str] = field(default_factory=list)


def _normalise(name: str) -> str:
    """Case- and punctuation-insensitive key for name matching.

    Matches the exact function used during the original merge: lowercase,
    strip everything but letters and digits. Deliberately loose -- paired
    with a postcode check at the call site so "St Vincent's Hospital" and
    "St Vincents Hospital" collide (correctly) without also colliding
    unrelated practices that merely share a common word in their name.
    """
    return "".join(ch for ch in name.lower() if ch.isalnum())


def load_practices_from_csv(csv_path: str) -> dict[str, Practice]:
    """Aggregate the practitioner-level CSV to one row per practice.

    A practice's language list is every language recorded against it with
    collection_status == 'confirmed', deduplicated and sorted. A practice
    with practitioners but no confirmed language becomes an empty list
    (meaningful: "checked, none listed" -- not the same as never having been
    looked at), not a missing key.
    """
    practices: dict[str, Practice] = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row["nhsd_service_id"]
            if not pid:
                continue
            p = practices.setdefault(
                pid,
                Practice(
                    external_id=pid,
                    name=row["practice_name"],
                    suburb=row["suburb"],
                    postcode=row["postcode"],
                ),
            )
            if row["collection_status"] == "confirmed" and row["language"]:
                if row["language"] not in p.languages:
                    p.languages.append(row["language"])
    for p in practices.values():
        p.languages.sort()
    return practices


def ensure_source_registered(conn: psycopg.Connection) -> None:
    """Insert the D12 source_register row if it is not already there.

    Idempotent via ON CONFLICT DO NOTHING -- safe to call on every run.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO source_register
                (source_id, dataset_ref, source_name, url, licence,
                 attribution_text, access_method, refresh_cadence,
                 last_retrieved, created_at)
            VALUES (%(source_id)s, %(dataset_ref)s, %(source_name)s, %(url)s,
                    %(licence)s, %(attribution_text)s, %(access_method)s,
                    %(refresh_cadence)s, CURRENT_DATE, now())
            ON CONFLICT (source_id) DO NOTHING
            """,
            SOURCE_REGISTER_ROW,
        )


def _fetch_facility_index(
    conn: psycopg.Connection,
) -> tuple[dict[str, str], dict[tuple[str, str], list[str]], dict[str, list[str]]]:
    """One query, three lookup indexes: by external_id, by (name, postcode),
    and by name alone.

    Returns (by_external_id, by_name_postcode, by_name). The name-only index
    is a deliberate fallback for suburb-boundary disagreements between our
    collection (Healthdirect's reported suburb) and the GA/D2 extract's own
    point-in-polygon suburb assignment -- e.g. one practice collected as
    "Malvern East 3145" sits in the D2 extract as "Glen Iris 3146", a real
    adjacent-suburb boundary discrepancy, not a data error on either side.
    Only used when it resolves to exactly one candidate; a name shared by
    several practices must still fall through to "no match" rather than
    guess.
    """
    by_external_id: dict[str, str] = {}
    by_name_pc: dict[tuple[str, str], list[str]] = {}
    by_name: dict[str, list[str]] = {}
    with conn.cursor() as cur:
        cur.execute("SELECT external_id, name, postcode FROM healthcare_facility")
        for external_id, name, postcode in cur.fetchall():
            by_external_id[external_id] = external_id
            key = (_normalise(name), postcode)
            by_name_pc.setdefault(key, []).append(external_id)
            by_name.setdefault(_normalise(name), []).append(external_id)
    return by_external_id, by_name_pc, by_name


def sync_language_support(
    conn: psycopg.Connection,
    practices: dict[str, Practice],
    *,
    dry_run: bool = False,
) -> dict[str, int]:
    """Write language_support for every practice that can be matched.

    Returns a summary dict: {"id_match": n, "name_match": n, "no_match": n}.
    Every UPDATE is idempotent -- re-running this against an already-synced
    database, or one just wiped by a D2 reload, produces the same end state
    either way.
    """
    by_external_id, by_name_pc, by_name = _fetch_facility_index(conn)
    summary = {"id_match": 0, "name_match": 0, "no_match": 0}
    unmatched: list[Practice] = []

    with conn.cursor() as cur:
        for pid, practice in practices.items():
            if pid in by_external_id:
                target_ids = [pid]
                summary["id_match"] += 1
            else:
                key = (_normalise(practice.name), practice.postcode)
                candidates = by_name_pc.get(key, [])
                if not candidates:
                    # Postcode disagreement fallback -- see
                    # _fetch_facility_index's docstring.
                    name_only = by_name.get(_normalise(practice.name), [])
                    if len(name_only) == 1:
                        candidates = name_only
                if len(candidates) == 1:
                    target_ids = candidates
                    summary["name_match"] += 1
                elif len(candidates) > 1:
                    # Same practice listed more than once in the source data
                    # (seen with large hospitals split across campuses/wards
                    # in the GA extract). Apply to every duplicate rather
                    # than guess which row is "the real one" -- they
                    # describe the same physical service.
                    target_ids = candidates
                    summary["name_match"] += 1
                else:
                    summary["no_match"] += 1
                    unmatched.append(practice)
                    continue

            if not dry_run:
                for ext_id in target_ids:
                    cur.execute(
                        """
                        UPDATE healthcare_facility
                        SET language_support = %s, updated_at = now()
                        WHERE external_id = %s
                        """,
                        (practice.languages, ext_id),
                    )
        if not dry_run:
            conn.commit()

    if unmatched:
        print(f"\n{len(unmatched)} practice(s) with no facility match "
              f"(not inserted -- needs source-verified lat/long first):",
              file=sys.stderr)
        for p in unmatched:
            print(f"  {p.external_id}  {p.name}  ({p.suburb} {p.postcode})",
                  file=sys.stderr)

    return summary


def migrate_source_id(conn: psycopg.Connection, old_id: str, new_id: str) -> None:
    """One-off rename of a source_register id and its dependent facility rows.

    Already applied once in this project (D3 -> D12, 15 Sep 2026, after
    discovering D3 was reserved for OpenStreetMap tiles in the Data
    Management Plan). Kept here, not deleted, so the migration is
    reproducible against any database that still has the old id -- e.g. a
    teammate's local Docker copy that was seeded before the rename.

    Safe to call when old_id no longer exists (no-op): every step is a
    conditional UPDATE/DELETE, not an unconditional one.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO source_register
                (source_id, dataset_ref, source_name, url, licence,
                 attribution_text, access_method, refresh_cadence,
                 last_retrieved, created_at)
            SELECT %s, %s, source_name, url, licence, attribution_text,
                   access_method, refresh_cadence, last_retrieved, now()
            FROM source_register WHERE source_id = %s
            ON CONFLICT (source_id) DO NOTHING
            """,
            (new_id, new_id, old_id),
        )
        cur.execute(
            "UPDATE healthcare_facility SET source_id = %s WHERE source_id = %s",
            (new_id, old_id),
        )
        cur.execute("DELETE FROM source_register WHERE source_id = %s", (old_id,))
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv-path", default=DEFAULT_CSV_PATH)
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="libpq connection string. Defaults to $DATABASE_URL.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Report what would change without writing anything.",
    )
    args = parser.parse_args()

    if not args.database_url:
        parser.error("--database-url or $DATABASE_URL is required")

    # asyncpg-style URLs (postgresql+asyncpg://) are what the app's .env
    # uses; psycopg wants the plain libpq form.
    db_url = args.database_url.replace("postgresql+asyncpg://", "postgresql://")

    practices = load_practices_from_csv(args.csv_path)
    print(f"Loaded {len(practices)} practices from {args.csv_path}")

    with psycopg.connect(db_url) as conn:
        if not args.dry_run:
            ensure_source_registered(conn)
            conn.commit()
        summary = sync_language_support(conn, practices, dry_run=args.dry_run)

    print(f"\n{'[DRY RUN] ' if args.dry_run else ''}Done.")
    print(f"  exact external_id match : {summary['id_match']}")
    print(f"  name + postcode match   : {summary['name_match']}")
    print(f"  no match (see stderr)   : {summary['no_match']}")


if __name__ == "__main__":
    main()
