"""Data loading and quarantine pipeline for the detection engine.

This module is the only place in engine/ that reads files. The pure math
functions in features.py and scorer.py receive DataFrames and arrays only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd

from engine.config import EngineConfig
from engine.errors import DataQualityError

# Canonical column names expected by the rest of the engine.
_CANONICAL_COLS = ["date", "store_id", "sku_id", "units_sold", "on_hand", "on_promo"]
# Source alias for on_hand in the raw CSV files.
_ON_HAND_ALIAS = "on_hand_eod"


@dataclass(frozen=True)
class QuarantineReport:
    """Summary of rows rejected during data loading.

    Attributes:
        total_quarantined: Total rows quarantined across all reasons.
        by_reason: Count of quarantined rows per reason string.
    """

    total_quarantined: int
    by_reason: dict[str, int] = field(default_factory=dict)


def _run_quarantine_pipeline(
    df: pd.DataFrame,
    config: EngineConfig,
) -> tuple[pd.DataFrame, QuarantineReport]:
    """Apply quarantine rules in order and return the cleaned DataFrame.

    Rules applied (in order):
      1. null_units_sold  — units_sold is NaN/None
      2. impossible_stock — on_hand < 0 (strictly negative)
      3. duplicate_key    — duplicate (date, store_id, sku_id); ALL copies removed

    Rows with units_sold < 0 are retained (non-evidence days, not quarantined).

    Raises:
        DataQualityError: if quarantine rate exceeds config.max_quarantine_rate.
    """
    total_rows = len(df)
    by_reason: dict[str, int] = {}
    quarantined_mask = pd.Series(False, index=df.index)

    # Rule 1: null units_sold
    null_sales = df["units_sold"].isna()
    quarantined_mask |= null_sales
    if null_sales.any():
        by_reason["null_units_sold"] = int(null_sales.sum())

    # Rule 2: impossible (strictly negative) on_hand — only on rows not already quarantined
    impossible_stock = (~quarantined_mask) & (df["on_hand"].notna()) & (df["on_hand"] < 0)
    quarantined_mask |= impossible_stock
    if impossible_stock.any():
        by_reason["impossible_stock"] = int(impossible_stock.sum())

    # Rule 3: duplicate (date, store_id, sku_id) — quarantine ALL copies
    not_yet_quarantined = df[~quarantined_mask]
    dup_mask_inner = not_yet_quarantined.duplicated(
        subset=["date", "store_id", "sku_id"], keep=False
    )
    if dup_mask_inner.any():
        dup_indices = not_yet_quarantined[dup_mask_inner].index
        quarantined_mask.loc[dup_indices] = True
        by_reason["duplicate_key"] = int(dup_mask_inner.sum())

    total_quarantined = int(quarantined_mask.sum())
    quarantine_rate = total_quarantined / total_rows if total_rows > 0 else 0.0

    if quarantine_rate > config.max_quarantine_rate:
        raise DataQualityError(
            f"Quarantine rate {quarantine_rate:.2%} exceeds threshold "
            f"{config.max_quarantine_rate:.2%} ({total_quarantined}/{total_rows} rows).",
            quarantine_rate=quarantine_rate,
            threshold=config.max_quarantine_rate,
        )

    cleaned = df[~quarantined_mask].copy()
    report = QuarantineReport(total_quarantined=total_quarantined, by_reason=by_reason)
    return cleaned, report


def _coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce columns to canonical dtypes after the alias rename."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["store_id"] = df["store_id"].astype(str).str.strip()
    df["sku_id"] = df["sku_id"].astype(str).str.strip()
    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce")
    df["on_hand"] = pd.to_numeric(df["on_hand"], errors="coerce")
    # on_promo: coerce truthy strings/ints to bool; missing → False
    if "on_promo" in df.columns:
        df["on_promo"] = (
            df["on_promo"]
            .fillna(False)
            .astype(str)
            .str.lower()
            .map({"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False})
            .fillna(False)
            .astype(bool)
        )
    else:
        df["on_promo"] = False
    return df


def load_csv(path: Path, config: EngineConfig) -> tuple[pd.DataFrame, QuarantineReport]:
    """Load a CSV observation file into a canonical DataFrame.

    Renames on_hand_eod → on_hand if present, coerces types, and runs the
    quarantine pipeline.

    Args:
        path: Path to the CSV file.
        config: Engine configuration controlling quarantine thresholds.

    Returns:
        A tuple of (cleaned_df, QuarantineReport).

    Raises:
        DataQualityError: if the quarantine rate exceeds config.max_quarantine_rate.
    """
    df = pd.read_csv(path, low_memory=False)
    # Rename on_hand_eod alias if present.
    if _ON_HAND_ALIAS in df.columns and "on_hand" not in df.columns:
        df = df.rename(columns={_ON_HAND_ALIAS: "on_hand"})
    df = _coerce_types(df)
    return _run_quarantine_pipeline(df, config)


def load_parquet(path: Path, config: EngineConfig) -> tuple[pd.DataFrame, QuarantineReport]:
    """Load a Parquet observation file using DuckDB column projection.

    Projects only the required columns to avoid loading the full dataset into memory.

    Args:
        path: Path to the Parquet file.
        config: Engine configuration controlling quarantine thresholds.

    Returns:
        A tuple of (cleaned_df, QuarantineReport).

    Raises:
        DataQualityError: if the quarantine rate exceeds config.max_quarantine_rate.
    """
    con = duckdb.connect()
    # Determine which on_hand column name exists in the parquet schema.
    schema_query = f"DESCRIBE SELECT * FROM read_parquet('{path}') LIMIT 0"
    schema_df = con.execute(schema_query).df()
    col_names = schema_df["column_name"].str.lower().tolist()
    on_hand_col = "on_hand_eod" if "on_hand_eod" in col_names else "on_hand"

    query = f"""
        SELECT
            date,
            store_id,
            sku_id,
            units_sold,
            {on_hand_col} AS on_hand,
            on_promo
        FROM read_parquet('{path}')
    """
    df = con.execute(query).df()
    con.close()
    df = _coerce_types(df)
    return _run_quarantine_pipeline(df, config)
