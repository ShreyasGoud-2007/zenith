#!/usr/bin/env python3
"""CLI command to idempotently load reports/score.json and reports/latest_alerts.json into SQLite.

Usage:
    python server/cli/load_alerts.py [--name RUN_NAME] [--db DATABASE_URL]
    python server/cli/load_alerts.py --help
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
_SCRIPT_DIR = Path(__file__).resolve().parent          # server/cli/
_SERVER_DIR = _SCRIPT_DIR.parent                       # server/
_REPO_ROOT = _SERVER_DIR.parent                        # phantom-radar-main/

if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

_SCORE_JSON = _REPO_ROOT / "reports" / "score.json"
_ALERTS_JSON = _REPO_ROOT / "reports" / "latest_alerts.json"

BASELINE_SCORE = 0.4099  # locked baseline (n_min_run=7)


def _load_json(path: Path, label: str) -> dict:  # type: ignore[type-arg]
    """Load and parse a JSON file, exiting 1 on any error."""
    if not path.exists():
        print(f"ERROR: {label} not found at {path}", file=sys.stderr)
        sys.exit(1)
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)  # type: ignore[no-any-return]
    except json.JSONDecodeError as exc:
        print(f"ERROR: {label} contains invalid JSON — {exc}", file=sys.stderr)
        sys.exit(1)


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Load detection run scores and alerts into SQLite.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument(
        "--name",
        default=None,
        help=(
            "Run name (default: optimized-n4-{YYYYMMDD-HHMMSS}). "
            "Must be unique; duplicate names are skipped idempotently."
        ),
    )
    p.add_argument(
        "--db",
        default=None,
        help="SQLite database URL (default: read from DATABASE_URL env / .env file).",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()

    # --- Resolve database URL ---
    if args.db:
        database_url = args.db
    else:
        from app.settings import get_database_url
        database_url = get_database_url()

    # --- Load JSON files ---
    score_data = _load_json(_SCORE_JSON, "reports/score.json")
    alerts_data = _load_json(_ALERTS_JSON, "reports/latest_alerts.json")

    # --- Extract run metadata ---
    run_name = args.name or f"optimized-n4-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
    n_stores: int | None = score_data.get("n_stores")
    primary_score: float | None = score_data.get("primary_score")
    row_recall: float | None = score_data.get("row_recall")
    episode_recall: float | None = score_data.get("episode_recall")
    flagged_count: int | None = score_data.get("n_submitted_rows_scored")

    run_metadata = {
        "name": run_name,
        "n_min_run": 4,
        "window": "dev",
        "primary_score": primary_score,
        "baseline_score": BASELINE_SCORE,
        "episode_recall": episode_recall,
        "row_recall": row_recall,
        "stores_monitored": n_stores,
        "flagged_count": flagged_count,
    }

    # --- Extract alert records ---
    raw_alerts: list[dict] = alerts_data.get("alerts", [])  # type: ignore[type-arg]
    alert_records = []
    for a in raw_alerts:
        risk_score = a.get("confidence") if a.get("confidence") is not None else a.get("score", 0.0)
        alert_records.append({
            "date": str(a.get("date", "")),
            "store_id": str(a.get("store_id", "")),
            "sku_id": str(a.get("sku_id", "")),
            "on_hand": a.get("on_hand"),
            "units_sold": a.get("rate"),        # 'rate' maps to units_sold
            "risk_score": float(risk_score),
            "is_phantom": None,
            "reason": None,
            "status": "open",
        })

    # --- Setup repository ---
    from app.repositories.orm import Base
    from app.repositories.sqlite import (
        SQLAlchemyAlertsRepository,
        create_db_engine,
        create_session_factory,
    )

    engine = create_db_engine(database_url)
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(database_url)
    repo = SQLAlchemyAlertsRepository(session_factory)

    # --- Idempotency check ---
    existing = repo.get_detection_runs()
    for run in existing:
        if run.name == run_name:
            print(f"Run '{run_name}' already exists (id={run.id}). Skipping.")
            return

    # --- Insert ---
    run_id = repo.create_detection_run(run_metadata)
    n_inserted = repo.create_alerts_batch(run_id, alert_records)
    print(f"Loaded {n_inserted} alerts into detection_run id={run_id} (name='{run_name}').")
    print(f"  primary_score={primary_score}, baseline_score={BASELINE_SCORE}")


if __name__ == "__main__":
    main()
