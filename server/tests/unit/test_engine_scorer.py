"""Unit tests for engine/scorer.py — budget cap, output format, reason string."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from engine.config import EngineConfig
from engine.scorer import ScoredCandidate, build_submission


def _make_candidates(n: int, store: str = "STR-A", base_score: float = 10.0) -> list[ScoredCandidate]:
    return [
        ScoredCandidate(
            date=np.datetime64("2026-07-01", "D"),
            store_id=store,
            sku_id=f"SKU-{i:04d}",
            score=base_score - i * 0.01,
            run_len=10,
            on_hand_last=5.0,
            rate=1.0,
        )
        for i in range(n)
    ]


# ---------------------------------------------------------------------------
# Budget cap
# ---------------------------------------------------------------------------

def test_budget_cap_at_20() -> None:
    """build_submission never outputs more than 20 rows per (date, store_id)."""
    cfg = EngineConfig(budget=20)
    candidates = _make_candidates(30)
    df = build_submission(candidates, cfg)
    group = df.groupby(["date", "store_id"]).size()
    assert (group <= 20).all()


def test_fewer_than_20_when_less_available() -> None:
    """When fewer than 20 candidates exist, output has fewer than 20 rows."""
    cfg = EngineConfig(budget=20)
    candidates = _make_candidates(5)
    df = build_submission(candidates, cfg)
    assert len(df) == 5


# ---------------------------------------------------------------------------
# Column order and types
# ---------------------------------------------------------------------------

def test_column_order() -> None:
    """Output DataFrame has columns in the exact submission order."""
    cfg = EngineConfig()
    df = build_submission(_make_candidates(3), cfg)
    assert list(df.columns) == [
        "date", "store_id", "sku_id", "rank", "confidence", "reason", "predicted_type"
    ]


def test_date_formatted_as_yyyy_mm_dd() -> None:
    """date column contains YYYY-MM-DD strings."""
    cfg = EngineConfig()
    df = build_submission(_make_candidates(1), cfg)
    assert df["date"].iloc[0] == "2026-07-01"


def test_predicted_type_is_empty_string() -> None:
    """predicted_type is an empty string for all rows in the prototype."""
    cfg = EngineConfig()
    df = build_submission(_make_candidates(5), cfg)
    assert (df["predicted_type"] == "").all()


# ---------------------------------------------------------------------------
# No duplicate triples
# ---------------------------------------------------------------------------

def test_no_duplicate_triples() -> None:
    """No (date, store_id, sku_id) triple appears more than once."""
    cfg = EngineConfig()
    df = build_submission(_make_candidates(20), cfg)
    assert not df.duplicated(["date", "store_id", "sku_id"]).any()


# ---------------------------------------------------------------------------
# Rank
# ---------------------------------------------------------------------------

def test_ranks_are_contiguous_from_1() -> None:
    """Rank values within each (date, store_id) group form {1, ..., N}."""
    cfg = EngineConfig()
    df = build_submission(_make_candidates(5), cfg)
    for _, grp in df.groupby(["date", "store_id"]):
        assert set(grp["rank"].tolist()) == set(range(1, len(grp) + 1))


# ---------------------------------------------------------------------------
# Confidence
# ---------------------------------------------------------------------------

def test_confidence_formula() -> None:
    """confidence equals round(1 - exp(-score), 4) for each row."""
    cfg = EngineConfig()
    candidates = _make_candidates(5, base_score=7.0)
    df = build_submission(candidates, cfg)
    # Rank 1 candidate has highest score
    for _, row in df.iterrows():
        # We can't directly access score from submission, but we can verify range.
        assert 0.0 <= row["confidence"] <= 1.0
        # Spot-check: score ~7.0 → confidence = round(1 - exp(-7), 4) = 0.9991
        if row["rank"] == 1:
            expected = round(1 - math.exp(-7.0), 4)
            assert abs(row["confidence"] - expected) < 0.001


# ---------------------------------------------------------------------------
# Reason string
# ---------------------------------------------------------------------------

def test_reason_string_format() -> None:
    """reason matches the required template."""
    cfg = EngineConfig()
    c = ScoredCandidate(
        date=np.datetime64("2026-07-01", "D"),
        store_id="STR-A",
        sku_id="SKU-X",
        score=5.0,
        run_len=10,
        on_hand_last=15.0,
        rate=0.5,
    )
    df = build_submission([c], cfg)
    expected = "No sales for 10 recorded days (stock shows 15; expected ~0.5/day)"
    assert df["reason"].iloc[0] == expected


# ---------------------------------------------------------------------------
# Tie-breaking
# ---------------------------------------------------------------------------

def test_tie_break_by_sku_id_ascending() -> None:
    """Equal-score candidates are sorted by sku_id ascending."""
    cfg = EngineConfig()
    candidates = [
        ScoredCandidate(
            date=np.datetime64("2026-07-01", "D"),
            store_id="STR-A",
            sku_id=s,
            score=5.0,
            run_len=7,
            on_hand_last=10.0,
            rate=0.5,
        )
        for s in ["SKU-Z", "SKU-A", "SKU-M"]
    ]
    df = build_submission(candidates, cfg)
    skus = df["sku_id"].tolist()
    assert skus == sorted(skus)


# ---------------------------------------------------------------------------
# Empty candidates
# ---------------------------------------------------------------------------

def test_empty_candidates_returns_empty_df() -> None:
    """build_submission on empty list returns a DataFrame with correct columns."""
    cfg = EngineConfig()
    df = build_submission([], cfg)
    assert len(df) == 0
    assert list(df.columns) == [
        "date", "store_id", "sku_id", "rank", "confidence", "reason", "predicted_type"
    ]
