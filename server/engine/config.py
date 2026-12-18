"""Engine configuration dataclass."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EngineConfig:
    """All tunable parameters for the detection engine.

    Attributes:
        n_min_run: Minimum consecutive silent recorded days before a pair is flagged.
        lookback: Recorded-day lookback window for rate estimation.
        min_rate_days: Minimum qualifying days required in the lookback window.
        max_quarantine_rate: Fraction of rows that may be quarantined before halting.
        budget: Maximum candidates per (date, store_id) pair.
    """

    n_min_run: int = 4
    lookback: int = 28
    min_rate_days: int = 7
    max_quarantine_rate: float = 0.10
    budget: int = 20

