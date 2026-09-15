# database-it-2

Standalone, self-contained copy of the practitioner-language loader, so it
can be re-run against Neon without needing the rest of the `it-2` project
checked out.

## Contents

- `load_practitioner_languages.py` — the loader (copied from
  `etl/load_practitioner_languages.py`, with `DEFAULT_CSV_PATH` pointed at
  this folder instead of the project root)
- `practitioner_languages_MERGED - Untitled.csv` — the source data it reads
- `requirements.txt` — the one dependency it needs (`psycopg`)

## What it does

Reads the CSV, aggregates it to one row per practice (deduplicated confirmed
languages), and writes `healthcare_facility.language_support` in Neon for
every practice it can match — by exact `external_id`, then by
name+postcode, then by name alone if unique. Every write is idempotent, so
it's safe to re-run any time. Unmatched practices are reported to stderr,
never guessed at or silently dropped.

It does **not** insert brand-new facility rows for practices with no match
in the database — that was a separate one-off step done by hand in a prior
session and isn't reproducible from this folder alone.

## How to run

```bash
pip install -r requirements.txt

# Preview only, writes nothing:
python load_practitioner_languages.py --dry-run --database-url "postgresql://..."

# Actually write:
python load_practitioner_languages.py --database-url "postgresql://..."
```

`--database-url` defaults to the `$DATABASE_URL` environment variable if
not passed. The Neon connection string is in the main project's `.env`
(`DATABASE_URL=...`) — it is **not** copied into this folder. Grab it from
there, or from your Neon dashboard, and pass it via `--database-url` or by
setting the environment variable yourself:

```bash
export DATABASE_URL="postgresql://..."
python load_practitioner_languages.py
```

Note: the connection string in the main project's `.env` uses the
`postgresql+asyncpg://` prefix in some places — this script wants a plain
`postgresql://` URL and strips the `+asyncpg` prefix automatically if you
pass the asyncpg-style one.
