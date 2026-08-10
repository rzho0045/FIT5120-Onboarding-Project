"""Report local integration prerequisites without printing secrets."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REQUIRED_RAW_FILES = (
    "ped_counts.csv",
    "ped_sensors.csv",
    "micro_readings.csv",
    "live_counts.csv",
    "landmarks.csv",
)


def main() -> int:
    load_dotenv(ROOT / ".env")
    database_ready = bool(os.getenv("DATABASE_URL", "").strip())
    missing = [name for name in REQUIRED_RAW_FILES if not (RAW / name).is_file()]

    print(f"Database URL: {'configured' if database_ready else 'MISSING'}")
    print(
        "Raw pipeline data: "
        + ("ready" if not missing else f"MISSING {len(missing)} file(s)")
    )
    for name in missing:
        print(f"  - data/raw/{name}")
    print(f"Backend config: {'ready' if (ROOT / 'backend/.env').is_file() else 'MISSING'}")
    print(f"Frontend real API config: {'ready' if (ROOT / 'frontend/.env').is_file() else 'MISSING'}")

    return 0 if database_ready and not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
