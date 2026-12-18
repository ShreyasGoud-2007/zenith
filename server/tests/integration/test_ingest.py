"""Integration tests for safe, idempotent ingest and hostile-file rejection."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.domain.models import SourceKind
from app.domain.scope import Role, Scope
from app.repositories.history import DuckDBHistoryReader
from app.repositories.sqlite import (
    SQLAlchemyAuditRepository,
    SQLAlchemySystemMetadataRepository,
    create_session_factory,
)
from app.services.ingest import (
    QualityGateError,
    SchemaMap,
    UploadSafetyError,
    ingest_file,
    load_schema_map,
)
from app.services.ingest.registry import QualityGateLimits
from app.services.ingest.safety import ParseTimeoutError, SafetyLimits


def _setup_db(
    tmp_path: Path,
) -> tuple[SQLAlchemySystemMetadataRepository, SQLAlchemyAuditRepository]:
    db_path = tmp_path / "ingest_test.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    server_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(server_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(server_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")
    sf = create_session_factory(db_url)
    return SQLAlchemySystemMetadataRepository(sf), SQLAlchemyAuditRepository(sf)


def _relaxed_schema(
    *,
    max_file_bytes: int = 1_000_000,
    max_quarantine_rate: float = 1.0,
    max_missing_day_rate: float = 1.0,
    parse_timeout_seconds: float = 15.0,
) -> SchemaMap:
    base = load_schema_map()
    return SchemaMap(
        version=base.version,
        limits=SafetyLimits(
            max_file_bytes=max_file_bytes,
            max_rows=base.limits.max_rows,
            max_cols=base.limits.max_cols,
            parse_timeout_seconds=parse_timeout_seconds,
        ),
        quality_gates=QualityGateLimits(
            max_quarantine_rate=max_quarantine_rate,
            max_missing_day_rate=max_missing_day_rate,
        ),
        column_aliases=base.column_aliases,
    )


def test_ingest_idempotent_and_preserves_missing_and_returns(tmp_path: Path) -> None:
    """Valid ingest writes Parquet+report, keeps gaps/returns, and re-ingest is a no-op."""
    meta_repo, audit_repo = _setup_db(tmp_path)
    csv_file = tmp_path / "renamed_cols.csv"
    # 2026-12-02 for (S1, K1) is omitted (missing row); (S1, K2) has blank sales
    csv_file.write_bytes(
        b"trading_date,store_code,item_id,sales_qty,stock_qty,promo\n"
        b"2026-12-01,S1,K1,4,10,1\n"
        b"2026-12-03,S1,K1,-2,8,0\n"
        b"2026-12-02,S1,K2,,5,0\n"
    )

    parquet_dir = tmp_path / "parquet"
    raw_store = tmp_path / "raw_store"
    reports_dir = tmp_path / "reports"

    outcome1 = ingest_file(
        csv_file,
        metadata_repo=meta_repo,
        audit_repo=audit_repo,
        raw_store_dir=raw_store,
        parquet_dir=parquet_dir,
        reports_dir=reports_dir,
        source_kind=SourceKind.REAL,
        reference_date=date(2026, 12, 16),
    )
    assert outcome1.status == "completed"
    assert outcome1.rows_in == 3
    assert outcome1.rows_out == 3
    assert outcome1.rows_quarantined == 0
    assert outcome1.raw_archive_path is not None and outcome1.raw_archive_path.is_file()
    assert outcome1.parquet_path is not None and outcome1.parquet_path.is_file()
    assert outcome1.report_path is not None and outcome1.report_path.is_file()

    # Missing rows stayed missing (3 rows out of 2 pairs * 3 days = 6, not 6 rows)
    reader = DuckDBHistoryReader(parquet_dir)
    scope = Scope(user_id="U1", role=Role.STORE_MANAGER, allowed_store_ids=frozenset({"S1"}))
    obs = reader.read_store_history(scope, store_id="S1")
    assert len(obs) == 3
    k1_dec3 = next(o for o in obs if o.sku_id == "K1" and o.obs_date == date(2026, 12, 3))
    assert k1_dec3.units_sold == -2.0  # negative return preserved, not coerced to 0
    k2_dec2 = next(o for o in obs if o.sku_id == "K2" and o.obs_date == date(2026, 12, 2))
    assert k2_dec2.units_sold is None  # blank stays None, not 0

    # Re-ingest is a strict no-op
    outcome2 = ingest_file(
        csv_file,
        metadata_repo=meta_repo,
        audit_repo=audit_repo,
        raw_store_dir=raw_store,
        parquet_dir=parquet_dir,
        reports_dir=reports_dir,
        source_kind=SourceKind.REAL,
        reference_date=date(2026, 12, 16),
    )
    assert outcome2.status == "skipped_idempotent"
    assert outcome2.run_id == outcome1.run_id
    assert len(list(parquet_dir.glob("*.parquet"))) == 1
    assert len(meta_repo.list_ingest_runs()) == 1


def test_hostile_corrupt_and_oversized_files_rejected(tmp_path: Path) -> None:
    """Corrupt magic bytes, NUL bytes, oversized files, and parse timeouts are rejected."""
    meta_repo, _ = _setup_db(tmp_path)

    # 1. Corrupt executable disguised as .csv
    exe_csv = tmp_path / "evil.csv"
    exe_csv.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00date,store_id,sku_id\n")
    with pytest.raises(UploadSafetyError, match="MZ"):
        ingest_file(
            exe_csv,
            metadata_repo=meta_repo,
            raw_store_dir=tmp_path / "raw_store",
            parquet_dir=tmp_path / "parquet",
            reports_dir=tmp_path / "reports",
        )

    # 2. Corrupt binary NUL bytes
    nul_csv = tmp_path / "corrupt.csv"
    nul_csv.write_bytes(b"date,store_id,sku_id\n2026-12-01,\x00S1,K1\n")
    with pytest.raises(UploadSafetyError, match="NUL"):
        ingest_file(
            nul_csv,
            metadata_repo=meta_repo,
            raw_store_dir=tmp_path / "raw_store",
            parquet_dir=tmp_path / "parquet",
            reports_dir=tmp_path / "reports",
        )

    # 3. Oversized file
    big_csv = tmp_path / "big.csv"
    big_csv.write_bytes(b"date,store_id,sku_id\n" + b"2026-12-01,S1,K1\n" * 50)
    with pytest.raises(UploadSafetyError, match="exceeds limit"):
        ingest_file(
            big_csv,
            metadata_repo=meta_repo,
            raw_store_dir=tmp_path / "raw_store",
            parquet_dir=tmp_path / "parquet",
            reports_dir=tmp_path / "reports",
            schema_map=_relaxed_schema(max_file_bytes=64),
        )

    # 4. Separate-process parse timeout
    small_csv = tmp_path / "slow.csv"
    small_csv.write_bytes(b"date,store_id,sku_id\n2026-12-01,S1,K1\n")
    with pytest.raises(ParseTimeoutError, match="timed out"):
        ingest_file(
            small_csv,
            metadata_repo=meta_repo,
            raw_store_dir=tmp_path / "raw_store",
            parquet_dir=tmp_path / "parquet",
            reports_dir=tmp_path / "reports",
            schema_map=_relaxed_schema(parse_timeout_seconds=0.2),
            worker_delay_seconds=2.0,
        )


def test_quarantine_bad_types_duplicates_and_formula_injection(tmp_path: Path) -> None:
    """Wrong-type columns, negative stock, duplicates, and =/+/-/@ cells are quarantined."""
    meta_repo, _ = _setup_db(tmp_path)
    bad_csv = tmp_path / "hostile_rows.csv"
    bad_csv.write_bytes(
        b"date,store_id,sku_id,units_sold,on_hand,on_promo\n"
        b"2026-12-01,S1,K1,3,10,0\n"
        b"2026-12-01,S1,K1,3,10,0\n"
        b"2026-12-02,S1,K2,not_a_num,10,0\n"
        b"2026-12-02,S1,K3,2,-5,0\n"
        b"2026-12-02,=CMD|calc,K4,1,5,0\n"
        b"2026-12-02,S1,+K5,1,5,0\n"
        b"2026-12-02,S1,-K6,1,5,0\n"
        b"2026-12-02,S1,@SUM(1),1,5,0\n"
        b"2026-12-02,S1,K7,=1+1,5,0\n"
    )

    outcome = ingest_file(
        bad_csv,
        metadata_repo=meta_repo,
        raw_store_dir=tmp_path / "raw_store",
        parquet_dir=tmp_path / "parquet",
        reports_dir=tmp_path / "reports",
        source_kind=SourceKind.SYNTHETIC,
        schema_map=_relaxed_schema(),
        reference_date=date(2026, 12, 16),
    )
    assert outcome.rows_in == 9
    assert outcome.rows_out == 1
    assert outcome.rows_quarantined == 8
    assert outcome.duplicate_count == 1
    assert outcome.impossible_value_count == 1
    assert outcome.formula_injection_count == 5

    q_rows = meta_repo.list_quarantine_rows(outcome.run_id)
    assert len(q_rows) == 8
    reasons = " | ".join(q.reason for q in q_rows)
    assert "Duplicate key" in reasons
    assert "Invalid numeric value" in reasons
    assert "Impossible negative on_hand" in reasons
    assert "Formula injection prefix" in reasons


def test_quality_gate_refuses_and_admin_override_audits(tmp_path: Path) -> None:
    """Quality gate blocks excessive quarantine rate unless an admin overrides with audit."""
    meta_repo, audit_repo = _setup_db(tmp_path)
    noisy_csv = tmp_path / "noisy.csv"
    noisy_csv.write_bytes(
        b"date,store_id,sku_id,units_sold,on_hand,on_promo\n"
        b"2026-12-01,S1,K1,3,10,0\n"
        b"2026-12-02,S1,K2,bad_val,10,0\n"
    )

    strict_schema = _relaxed_schema(max_quarantine_rate=0.05)
    with pytest.raises(QualityGateError, match="quarantine rate"):
        ingest_file(
            noisy_csv,
            metadata_repo=meta_repo,
            audit_repo=audit_repo,
            raw_store_dir=tmp_path / "raw_store",
            parquet_dir=tmp_path / "parquet",
            reports_dir=tmp_path / "reports",
            schema_map=strict_schema,
            reference_date=date(2026, 12, 16),
        )
    assert list((tmp_path / "parquet").glob("*.parquet")) == []

    # Same file with admin_override=True succeeds and writes an audit entry
    outcome = ingest_file(
        noisy_csv,
        metadata_repo=meta_repo,
        audit_repo=audit_repo,
        raw_store_dir=tmp_path / "raw_store",
        parquet_dir=tmp_path / "parquet",
        reports_dir=tmp_path / "reports",
        schema_map=strict_schema,
        reference_date=date(2026, 12, 16),
        admin_override=True,
        override_actor_user_id="ADMIN_1",
    )
    assert outcome.status == "completed_override"
    entries = audit_repo.list_entries()
    assert len(entries) == 1
    assert entries[0].action == "ingest.quality_gate_override"
    assert entries[0].actor_user_id == "ADMIN_1"
