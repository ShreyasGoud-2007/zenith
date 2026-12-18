"""Unit tests for engine/loader.py -- quarantine pipeline."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from engine.config import EngineConfig
from engine.errors import DataQualityError
from engine.loader import load_csv


def _make_df(**overrides: object) -> pd.DataFrame:
    base = {
        "date": ["2026-07-01"],
        "store_id": ["STR-A"],
        "sku_id": ["SKU-1"],
        "units_sold": [5.0],
        "on_hand_eod": [10.0],
        "on_promo": [0],
    }
    base.update(overrides)
    return pd.DataFrame(base)


def _csv(df: pd.DataFrame, tmp_path: Path) -> Path:
    p = tmp_path / "obs.csv"
    df.to_csv(p, index=False)
    return p


def test_on_hand_eod_renamed(tmp_path: Path) -> None:
    df, _ = load_csv(_csv(_make_df(), tmp_path), EngineConfig())
    assert "on_hand" in df.columns
    assert "on_hand_eod" not in df.columns


def test_null_units_sold_quarantined(tmp_path: Path) -> None:
    rows = pd.DataFrame({
        "date": ["2026-07-01", "2026-07-02"],
        "store_id": ["STR-A", "STR-A"],
        "sku_id": ["SKU-1", "SKU-1"],
        "units_sold": [5.0, None],
        "on_hand_eod": [10.0, 10.0],
        "on_promo": [0, 0],
    })
    # 1 of 2 rows = 50% > 10% default; use a relaxed threshold
    df, report = load_csv(_csv(rows, tmp_path), EngineConfig(max_quarantine_rate=0.9))
    assert report.total_quarantined == 1
    assert report.by_reason["null_units_sold"] == 1
    assert len(df) == 1


def test_negative_on_hand_quarantined(tmp_path: Path) -> None:
    rows = pd.DataFrame({
        "date": ["2026-07-01", "2026-07-02"],
        "store_id": ["STR-A", "STR-A"],
        "sku_id": ["SKU-1", "SKU-1"],
        "units_sold": [5.0, 3.0],
        "on_hand_eod": [10.0, -1.0],
        "on_promo": [0, 0],
    })
    df, report = load_csv(_csv(rows, tmp_path), EngineConfig(max_quarantine_rate=0.9))
    assert report.total_quarantined == 1
    assert report.by_reason["impossible_stock"] == 1
    assert len(df) == 1


def test_zero_on_hand_not_quarantined(tmp_path: Path) -> None:
    rows = _make_df(**{"on_hand_eod": [0.0]})
    df, report = load_csv(_csv(rows, tmp_path), EngineConfig())
    assert report.total_quarantined == 0
    assert len(df) == 1


def test_duplicate_key_quarantined(tmp_path: Path) -> None:
    rows = pd.DataFrame({
        "date": ["2026-07-01", "2026-07-01", "2026-07-02"],
        "store_id": ["STR-A", "STR-A", "STR-A"],
        "sku_id": ["SKU-1", "SKU-1", "SKU-1"],
        "units_sold": [5.0, 3.0, 2.0],
        "on_hand_eod": [10.0, 8.0, 7.0],
        "on_promo": [0, 0, 0],
    })
    df, report = load_csv(_csv(rows, tmp_path), EngineConfig(max_quarantine_rate=0.9))
    assert report.total_quarantined == 2
    assert report.by_reason["duplicate_key"] == 2
    assert len(df) == 1


def test_negative_units_sold_retained(tmp_path: Path) -> None:
    rows = pd.DataFrame({
        "date": ["2026-07-01", "2026-07-02"],
        "store_id": ["STR-A", "STR-A"],
        "sku_id": ["SKU-1", "SKU-1"],
        "units_sold": [5.0, -1.0],
        "on_hand_eod": [10.0, 11.0],
        "on_promo": [0, 0],
    })
    df, report = load_csv(_csv(rows, tmp_path), EngineConfig())
    assert report.total_quarantined == 0
    assert len(df) == 2
    assert (df["units_sold"] < 0).sum() == 1


def test_data_quality_error_on_high_quarantine_rate(tmp_path: Path) -> None:
    cfg = EngineConfig(max_quarantine_rate=0.10)
    rows = pd.DataFrame({
        "date": ["2026-07-0" + str(i) for i in range(1, 6)],
        "store_id": ["STR-A"] * 5,
        "sku_id": ["SKU-1"] * 5,
        "units_sold": [5.0, None, None, 3.0, 2.0],
        "on_hand_eod": [10.0] * 5,
        "on_promo": [0] * 5,
    })
    with pytest.raises(DataQualityError) as exc_info:
        load_csv(_csv(rows, tmp_path), cfg)
    assert exc_info.value.quarantine_rate > cfg.max_quarantine_rate


def test_quarantine_report_total_equals_sum_of_reasons(tmp_path: Path) -> None:
    cfg = EngineConfig(max_quarantine_rate=1.1)  # allow 100% quarantine for this structural test
    rows = pd.DataFrame({
        "date": ["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-03"],
        "store_id": ["STR-A"] * 4,
        "sku_id": ["SKU-1"] * 4,
        "units_sold": [None, 5.0, 2.0, 3.0],
        "on_hand_eod": [10.0, -1.0, 8.0, 8.0],
        "on_promo": [0] * 4,
    })
    _, report = load_csv(_csv(rows, tmp_path), cfg)
    assert report.total_quarantined == sum(report.by_reason.values())

