#!/usr/bin/env python3
"""CLI runner for the phantom stock-out detection engine.

Usage examples:
    # Run on 2-store sample, dev window, score with evaluate.py:
    python server/cli/run_engine.py --sample --window dev

    # Run on full parquet, both windows:
    python server/cli/run_engine.py --window both
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup — resolve repo root relative to this script's location.
# ---------------------------------------------------------------------------
_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent  # server/cli/.. = server/.. = repo root? No:
# Layout: phantom-radar-main/server/cli/run_engine.py
#          phantom-radar-main/ is the repo root
_SERVER_DIR = _SCRIPT_DIR.parent  # server/
_REPO_ROOT = _SERVER_DIR.parent   # phantom-radar-main/

# Ensure the server/ directory is on sys.path so engine/ is importable.
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

from engine import (  # noqa: E402
    EngineConfig,
    DataQualityError,
    build_matrices,
    build_submission,
    compute_rate,
    compute_run,
    load_csv,
    load_parquet,
    score_all,
)

_DEV_WINDOW = ("2026-06-04", "2026-09-02")
_TEST_WINDOW = ("2026-09-03", "2026-09-30")

_SAMPLE_CSV_REL = Path("data") / "raw" / "daily_sales_inventory_sample_2stores.csv"
_FULL_PARQUET_REL = Path("data") / "parquet" / "daily_sales_inventory.parquet"
_TRUTH_CSV_REL = Path("data") / "raw" / "dev_truth.csv"
_EVALUATE_PY_REL = Path("reference") / "evaluate.py"


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Phantom Radar detection engine — generate submission CSVs and score.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument(
        "--data-dir",
        type=Path,
        default=_REPO_ROOT,
        help="Root directory containing data/ and reference/ subdirectories.",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=_REPO_ROOT / "submission",
        help="Directory where submission CSVs are written.",
    )
    p.add_argument(
        "--window",
        choices=["dev", "test", "both"],
        default="dev",
        help="Which scoring window(s) to generate.",
    )
    p.add_argument(
        "--sample",
        action="store_true",
        help="Load 2-store sample CSV instead of full Parquet.",
    )
    return p.parse_args()


def _run_pipeline(args: argparse.Namespace) -> None:
    data_dir: Path = args.data_dir
    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # --- Load data ---
    cfg = EngineConfig()
    if args.sample:
        data_path = data_dir / _SAMPLE_CSV_REL
        print(f"Loading sample CSV: {data_path}", file=sys.stderr)
        df, qr = load_csv(data_path, cfg)
    else:
        data_path = data_dir / _FULL_PARQUET_REL
        print(f"Loading full Parquet: {data_path}", file=sys.stderr)
        df, qr = load_parquet(data_path, cfg)

    if qr.total_quarantined > 0:
        print(
            f"[quarantine] {qr.total_quarantined} rows quarantined: {qr.by_reason}",
            file=sys.stderr,
        )

    # --- Build matrices and compute features ---
    print("Building observation matrices...", file=sys.stderr)
    om = build_matrices(df)
    run = compute_run(om)
    rate = compute_rate(om, run, cfg)

    n_stores = len(set(om.store))
    print(
        f"Matrix: {om.dates.shape[0]} dates × {om.sales.shape[1]} SKU-store pairs "
        f"across {n_stores} store(s).",
        file=sys.stderr,
    )

    # --- Score each requested window ---
    windows: list[tuple[str, tuple[str, str], str]] = []
    if args.window in ("dev", "both"):
        windows.append(("dev", _DEV_WINDOW, "R1_predictions_dev.csv"))
    if args.window in ("test", "both"):
        windows.append(("test", _TEST_WINDOW, "R1_predictions.csv"))

    all_candidates = []
    sub_csv_dev: Path | None = None

    for window_name, window_dates, filename in windows:
        print(
            f"Scoring {window_name} window ({window_dates[0]} to {window_dates[1]})...",
            file=sys.stderr,
        )
        candidates = score_all(om, run, rate, cfg, window_dates)
        sub_df = build_submission(candidates, cfg)

        out_path = output_dir / filename
        sub_df.to_csv(out_path, index=False)
        print(
            f"  Wrote {len(sub_df):,} rows to {out_path}",
            file=sys.stderr,
        )

        if window_name == "dev":
            sub_csv_dev = out_path
            all_candidates.extend(candidates)
        else:
            all_candidates.extend(candidates)

    # --- Write latest_alerts.json ---
    reports_dir = data_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    alerts_path = reports_dir / "latest_alerts.json"

    # Build top-5-per-store alerts from all windows combined.
    from collections import defaultdict

    by_store: dict[str, list[dict]] = defaultdict(list)
    for c in all_candidates:
        import math

        confidence = round(1.0 - math.exp(-c.score), 4)
        by_store[c.store_id].append(
            {
                "date": str(c.date),
                "store_id": c.store_id,
                "sku_id": c.sku_id,
                "confidence": confidence,
                "score": round(c.score, 4),
                "run_len": c.run_len,
                "on_hand": round(c.on_hand_last, 1),
                "rate": round(c.rate, 2),
            }
        )

    alerts = []
    for store_id, store_cands in sorted(by_store.items()):
        top5 = sorted(store_cands, key=lambda x: x["confidence"], reverse=True)[:5]
        alerts.extend(top5)

    total_candidates = sum(len(v) for v in by_store.values())
    summary = {
        "store_count": len(by_store),
        "total_candidates": total_candidates,
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "data_source": str(data_path.name),
        "window": args.window,
    }

    with alerts_path.open("w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "alerts": alerts}, fh, indent=2)
    print(f"Wrote {alerts_path}", file=sys.stderr)

    # --- Score dev window with reference/evaluate.py ---
    if sub_csv_dev is not None:
        evaluate_py = data_dir / _EVALUATE_PY_REL
        truth_csv = data_dir / _TRUTH_CSV_REL
        score_json = reports_dir / "score.json"

        if not evaluate_py.exists():
            print(
                f"[warn] reference/evaluate.py not found at {evaluate_py}; skipping scoring.",
                file=sys.stderr,
            )
        elif not truth_csv.exists():
            print(
                f"[warn] dev_truth.csv not found at {truth_csv}; skipping scoring.",
                file=sys.stderr,
            )
        else:
            print("Scoring with reference/evaluate.py...", file=sys.stderr)
            result = subprocess.run(
                [
                    sys.executable,
                    str(evaluate_py),
                    "--submission", str(sub_csv_dev),
                    "--truth", str(truth_csv),
                    "--out", str(score_json),
                ],
                capture_output=False,  # let evaluate.py print its own output
                text=True,
            )
            if result.returncode == 0 and score_json.exists():
                with score_json.open(encoding="utf-8") as fh:
                    score_data = json.load(fh)
                primary = score_data.get("primary_score", "N/A")
                ceiling = score_data.get("ceiling_precision_at_20", "N/A")
                row_recall = score_data.get("row_recall", "N/A")
                print(f"\n{'='*50}")
                print(f"  primary_score (precision@20) : {primary}")
                print(f"  ceiling                      : {ceiling}")
                print(f"  row_recall                   : {row_recall}")
                print(f"{'='*50}\n")
            else:
                print(
                    "[warn] evaluate.py exited with non-zero code; check output above.",
                    file=sys.stderr,
                )


def main() -> None:
    args = _parse_args()
    try:
        _run_pipeline(args)
    except DataQualityError as exc:
        print(f"ERROR: Data quality gate failed — {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Unexpected failure — {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
