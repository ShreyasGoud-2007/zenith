"""Deterministic synthetic retail data generator and database seeder (`source=synthetic`)."""

from __future__ import annotations

import argparse
import csv
import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from alembic import command
from alembic.config import Config
from app.domain.models import IngestRun, Sku, SourceKind, Store
from app.repositories.sqlite import SQLAlchemySystemMetadataRepository, create_session_factory
from app.services.ingest.pipeline import CANONICAL_ARROW_SCHEMA
from app.settings import get_database_url

TRUTH_ARROW_SCHEMA = pa.schema(
    [
        ("date", pa.date32()),
        ("store_id", pa.string()),
        ("sku_id", pa.string()),
        ("is_phantom", pa.bool_()),
        ("issue_type", pa.string()),
        ("source", pa.string()),
    ]
)

CATEGORIES = ("Dairy", "Beverages", "Snacks", "Staples", "Bakery", "Personal Care", "Household")
STORE_FORMATS = ("Urban", "Express", "Hypermarket")
REGIONS = ("South", "West", "North", "East")


@dataclass(frozen=True)
class SyntheticConfig:
    """Parameters for generating synthetic retail history."""

    seed: int = 42
    num_stores: int = 25
    num_skus: int = 800
    num_days: int = 540
    end_date: date = date(2026, 12, 16)
    sample_stores: int = 3
    sample_skus: int = 40
    sample_days: int = 120


def _run_migrations(database_url: str) -> None:
    server_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(server_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(server_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def generate_synthetic_dataset(
    *,
    parquet_dir: Path,
    samples_dir: Path,
    database_url: str,
    cfg: SyntheticConfig | None = None,
) -> dict[str, int | str]:
    """Generate 25x800x540 synthetic Parquet data, hidden truth, DB catalog, and committed sample.

    All outputs carry `source='synthetic'`.
    """
    conf = cfg if cfg is not None else SyntheticConfig()
    rng = np.random.default_rng(conf.seed)
    now = datetime.now(UTC)

    parquet_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)

    obs_path = parquet_dir / "observations_synthetic.parquet"
    truth_path = parquet_dir / "synthetic_truth.parquet"

    start_date = conf.end_date - timedelta(days=conf.num_days - 1)
    all_dates = np.array(
        [start_date + timedelta(days=i) for i in range(conf.num_days)],
        dtype=object,
    )
    weekdays = np.array([(start_date + timedelta(days=i)).weekday() for i in range(conf.num_days)])
    weekday_mult = np.where(weekdays >= 5, 1.25, 0.95)

    store_ids = [f"S{i + 1:03d}" for i in range(conf.num_stores)]
    sku_ids = [f"SKU{j + 1:04d}" for j in range(conf.num_skus)]

    stores: list[Store] = []
    store_scale = np.empty(conf.num_stores, dtype=np.float64)
    closed_mask = np.zeros((conf.num_stores, conf.num_days), dtype=bool)
    for s_idx, sid in enumerate(store_ids):
        fmt = STORE_FORMATS[s_idx % len(STORE_FORMATS)]
        reg = REGIONS[s_idx % len(REGIONS)]
        stores.append(
            Store(
                store_id=sid,
                name=f"Synthetic {fmt} {sid}",
                store_format=fmt,
                region=reg,
                timezone="Asia/Kolkata",
                source=SourceKind.SYNTHETIC,
                created_at=now,
            )
        )
        store_scale[s_idx] = {"Express": 0.75, "Urban": 1.0, "Hypermarket": 1.35}[fmt]
        # Plant 4-6 random store closure days per store (rows omitted, never zero-filled)
        closure_days = rng.choice(conf.num_days, size=int(rng.integers(4, 7)), replace=False)
        closed_mask[s_idx, closure_days] = True

    skus: list[Sku] = []
    sku_base_rate = np.empty(conf.num_skus, dtype=np.float64)
    sku_launch_day = np.zeros(conf.num_skus, dtype=np.int64)
    sku_delist_day = np.full(conf.num_skus, conf.num_days + 10, dtype=np.int64)

    for k_idx, kid in enumerate(sku_ids):
        cat = CATEGORIES[k_idx % len(CATEGORIES)]
        price = float(np.round(rng.uniform(25.0, 450.0), 2))
        margin = float(np.round(price * rng.uniform(0.15, 0.35), 2))
        skus.append(
            Sku(
                sku_id=kid,
                name=f"Synthetic {cat} {kid}",
                category=cat,
                unit_price=price,
                unit_margin=margin,
                source=SourceKind.SYNTHETIC,
                created_at=now,
            )
        )
        if k_idx < int(0.18 * conf.num_skus):
            # Slow movers
            sku_base_rate[k_idx] = float(rng.uniform(0.04, 0.14))
        elif k_idx < int(0.85 * conf.num_skus):
            sku_base_rate[k_idx] = float(rng.uniform(0.5, 4.0))
        else:
            # Fast movers
            sku_base_rate[k_idx] = float(rng.uniform(4.5, 14.0))

        # New SKUs (~8%) launch midway through history (pre-launch rows omitted)
        if k_idx % 13 == 0:
            sku_launch_day[k_idx] = int(rng.integers(conf.num_days // 3, (2 * conf.num_days) // 3))

        # Chain-wide delisted SKUs (~3%) vanish after a delist date
        if k_idx % 33 == 1:
            sku_delist_day[k_idx] = int(rng.integers(conf.num_days // 2, conf.num_days - 30))

    # Planted systemic phantom episodes across many stores (P1)
    systemic_skus = [10, 45, 120]
    systemic_start_day = {10: conf.num_days - 40, 45: conf.num_days - 90, 120: conf.num_days - 22}
    systemic_duration = 16

    sample_obs_rows: list[list[object]] = []
    sample_truth_rows: list[list[object]] = []
    sample_day_cutoff = conf.num_days - conf.sample_days

    run_id = f"syn_{now.strftime('%Y%m%d_%H%M%S')}_seed{conf.seed}"
    total_obs_rows = 0
    total_phantom_rows = 0

    obs_writer = pq.ParquetWriter(obs_path, CANONICAL_ARROW_SCHEMA, compression="zstd")
    truth_writer = pq.ParquetWriter(truth_path, TRUTH_ARROW_SCHEMA, compression="zstd")
    try:
        day_indices = np.arange(conf.num_days, dtype=np.int64)
        for s_idx, sid in enumerate(store_ids):
            # Build (num_skus, num_days) vectorized matrices for one store
            active_mask = (
                (~closed_mask[s_idx])[None, :]
                & (day_indices[None, :] >= sku_launch_day[:, None])
                & (day_indices[None, :] < sku_delist_day[:, None])
            )

            promo_mask = rng.random((conf.num_skus, conf.num_days)) < 0.08
            rates = (
                sku_base_rate[:, None]
                * store_scale[s_idx]
                * weekday_mult[None, :]
                * np.where(promo_mask, 1.55, 1.0)
            )
            sales = rng.poisson(rates).astype(np.float64)

            # Genuine stock-outs (~4% of store-sku-days): on_hand = 0 and units_sold = 0
            stockout_mask = rng.random((conf.num_skus, conf.num_days)) < 0.04
            on_hand = np.maximum(
                1.0,
                np.round(rates * rng.uniform(3.0, 9.0, size=(conf.num_skus, conf.num_days))),
            )
            on_hand[stockout_mask] = 0.0
            sales[stockout_mask] = 0.0

            is_phantom = np.zeros((conf.num_skus, conf.num_days), dtype=bool)
            issue_type = np.full((conf.num_skus, conf.num_days), "normal", dtype=object)

            # Plant ~3% store-local phantom episodes (steady positive stock, zero sales)
            local_phantom_skus = rng.choice(
                conf.num_skus, size=max(1, int(0.03 * conf.num_skus)), replace=False
            )
            for k_idx in local_phantom_skus:
                if k_idx in systemic_skus:
                    continue
                low_day = int(sku_launch_day[k_idx]) + 15
                high_day = min(int(sku_delist_day[k_idx]), conf.num_days) - 20
                if high_day <= low_day:
                    continue
                ep_start = int(rng.integers(low_day, high_day))
                ep_len = int(rng.integers(7, 22))
                ep_end = min(ep_start + ep_len, int(sku_delist_day[k_idx]), conf.num_days)
                sales[k_idx, ep_start:ep_end] = 0.0
                on_hand[k_idx, ep_start:ep_end] = float(rng.integers(3, 15))
                is_phantom[k_idx, ep_start:ep_end] = True
                issue_type[k_idx, ep_start:ep_end] = "phantom_local"

            # Plant systemic phantom episodes across >=15 stores
            if s_idx < 18:
                for k_idx in systemic_skus:
                    ep_start = systemic_start_day[k_idx]
                    ep_end = min(ep_start + systemic_duration, conf.num_days)
                    sales[k_idx, ep_start:ep_end] = 0.0
                    on_hand[k_idx, ep_start:ep_end] = 8.0
                    is_phantom[k_idx, ep_start:ep_end] = True
                    issue_type[k_idx, ep_start:ep_end] = "phantom_systemic"

            # Keep only active (recorded) rows; missing rows stay missing
            k_pos, d_pos = np.nonzero(active_mask)
            n_rows = len(k_pos)
            total_obs_rows += n_rows
            total_phantom_rows += int(is_phantom[k_pos, d_pos].sum())

            sku_arr = np.array(sku_ids, dtype=object)[k_pos]
            date_arr = all_dates[d_pos]
            store_arr = np.full(n_rows, sid, dtype=object)
            source_arr = np.full(n_rows, str(SourceKind.SYNTHETIC), dtype=object)
            run_arr = np.full(n_rows, run_id, dtype=object)

            obs_batch = pa.table(
                {
                    "date": pa.array(date_arr, type=pa.date32()),
                    "store_id": pa.array(store_arr, type=pa.string()),
                    "sku_id": pa.array(sku_arr, type=pa.string()),
                    "units_sold": pa.array(sales[k_pos, d_pos], type=pa.float64()),
                    "on_hand": pa.array(on_hand[k_pos, d_pos], type=pa.float64()),
                    "on_promo": pa.array(promo_mask[k_pos, d_pos], type=pa.bool_()),
                    "source": pa.array(source_arr, type=pa.string()),
                    "ingest_run_id": pa.array(run_arr, type=pa.string()),
                },
                schema=CANONICAL_ARROW_SCHEMA,
            )
            obs_writer.write_batch(obs_batch.to_batches()[0])

            # Write truth rows only for phantom rows + small normal sample to keep truth compact
            truth_sel = is_phantom[k_pos, d_pos]
            if truth_sel.any():
                truth_batch = pa.table(
                    {
                        "date": pa.array(date_arr[truth_sel], type=pa.date32()),
                        "store_id": pa.array(store_arr[truth_sel], type=pa.string()),
                        "sku_id": pa.array(sku_arr[truth_sel], type=pa.string()),
                        "is_phantom": pa.array(
                            is_phantom[k_pos[truth_sel], d_pos[truth_sel]], type=pa.bool_()
                        ),
                        "issue_type": pa.array(
                            issue_type[k_pos[truth_sel], d_pos[truth_sel]], type=pa.string()
                        ),
                        "source": pa.array(source_arr[truth_sel], type=pa.string()),
                    },
                    schema=TRUTH_ARROW_SCHEMA,
                )
                truth_writer.write_batch(truth_batch.to_batches()[0])

            # Collect committed sample (3 stores x 40 SKUs x 120 days)
            if s_idx < conf.sample_stores:
                sample_mask = (k_pos < conf.sample_skus) & (d_pos >= sample_day_cutoff)
                for idx in np.nonzero(sample_mask)[0]:
                    k_i = int(k_pos[idx])
                    d_i = int(d_pos[idx])
                    d_iso = all_dates[d_i].isoformat()
                    sample_obs_rows.append(
                        [
                            d_iso,
                            sid,
                            sku_ids[k_i],
                            int(sales[k_i, d_i]),
                            int(on_hand[k_i, d_i]),
                            int(bool(promo_mask[k_i, d_i])),
                            str(SourceKind.SYNTHETIC),
                        ]
                    )
                    if bool(is_phantom[k_i, d_i]):
                        sample_truth_rows.append(
                            [
                                d_iso,
                                sid,
                                sku_ids[k_i],
                                1,
                                str(issue_type[k_i, d_i]),
                                str(SourceKind.SYNTHETIC),
                            ]
                        )
    finally:
        obs_writer.close()
        truth_writer.close()

    # Write committed synthetic samples to data/samples/
    _write_csv(
        samples_dir / "observations_sample.csv",
        ["date", "store_id", "sku_id", "units_sold", "on_hand", "on_promo", "source"],
        sample_obs_rows,
    )
    _write_csv(
        samples_dir / "stores_sample.csv",
        ["store_id", "name", "store_format", "region", "timezone", "source"],
        [
            [s.store_id, s.name, s.store_format, s.region, s.timezone, str(s.source)]
            for s in stores[: conf.sample_stores]
        ],
    )
    _write_csv(
        samples_dir / "skus_sample.csv",
        ["sku_id", "name", "category", "unit_price", "unit_margin", "source"],
        [
            [sk.sku_id, sk.name, sk.category, sk.unit_price, sk.unit_margin, str(sk.source)]
            for sk in skus[: conf.sample_skus]
        ],
    )
    _write_csv(
        samples_dir / "truth_sample.csv",
        ["date", "store_id", "sku_id", "is_phantom", "issue_type", "source"],
        sample_truth_rows,
    )

    _run_migrations(database_url)
    meta_repo = SQLAlchemySystemMetadataRepository(create_session_factory(database_url))
    meta_repo.upsert_stores_and_skus(stores, skus)
    obs_sha = _sha256_file(obs_path)
    meta_repo.record_ingest_run(
        IngestRun(
            run_id=run_id,
            adapter_name="synthetic_generator_v1",
            file_sha256=obs_sha,
            rows_in=total_obs_rows,
            rows_out=total_obs_rows,
            rows_quarantined=0,
            status="completed",
            report_path=str(obs_path),
            source=SourceKind.SYNTHETIC,
            started_at=now,
            finished_at=datetime.now(UTC),
        ),
        [],
    )

    return {
        "run_id": run_id,
        "seed": conf.seed,
        "stores": conf.num_stores,
        "skus": conf.num_skus,
        "days": conf.num_days,
        "total_obs_rows": total_obs_rows,
        "total_phantom_rows": total_phantom_rows,
        "sample_rows": len(sample_obs_rows),
        "obs_parquet": str(obs_path),
        "obs_sha256": obs_sha,
    }


def _write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> int:
    """CLI entrypoint for `make seed-synthetic`."""
    parser = argparse.ArgumentParser(description="Generate synthetic retail dataset and sample.")
    parser.add_argument("--seed", type=int, default=42, help="Explicit PRNG seed (default: 42)")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    database_url = get_database_url()
    summary = generate_synthetic_dataset(
        parquet_dir=repo_root / "data" / "parquet",
        samples_dir=repo_root / "data" / "samples",
        database_url=database_url,
        cfg=SyntheticConfig(seed=args.seed),
    )
    print(
        f"Seeded synthetic dataset (source=synthetic, seed={summary['seed']}): "
        f"{summary['stores']} stores x {summary['skus']} SKUs x {summary['days']} days -> "
        f"{summary['total_obs_rows']:,} rows "
        f"({summary['total_phantom_rows']:,} planted phantom rows), "
        f"sample={summary['sample_rows']:,} rows in data/samples/."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
