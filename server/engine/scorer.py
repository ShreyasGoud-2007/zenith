"""Pure scoring and submission-building functions for the detection engine.

No I/O, no clocks, no network. All inputs are passed explicitly.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from engine.config import EngineConfig
from engine.features import ObservationMatrices

_DEV_WINDOW = ("2026-06-04", "2026-09-02")
_TEST_WINDOW = ("2026-09-03", "2026-09-30")


@dataclass
class ScoredCandidate:
    """Lightweight record for a single flagged (date, store, sku) triple.

    Attributes:
        date: The business day this list entry is for (day D).
        store_id: Store identifier.
        sku_id: SKU identifier.
        score: rate × run (raw suspicion score).
        run_len: Length of the consecutive silent run (for reason string).
        on_hand_last: Last recorded on_hand value up to D-1 (for reason string).
        rate: Demand rate (for reason string and confidence).
    """

    date: np.datetime64
    store_id: str
    sku_id: str
    score: float
    run_len: int
    on_hand_last: float
    rate: float


def score_all(
    om: ObservationMatrices,
    run: np.ndarray,
    rate: np.ndarray,
    config: EngineConfig,
    window: tuple[str, str],
) -> list[ScoredCandidate]:
    """Find all flagged candidates for every day D in window.

    For each day D, looks at t = index of D-1 in dates. Emits a ScoredCandidate
    for every (store, sku) pair satisfying all four conditions:
      - run[t] >= config.n_min_run
      - onhand[t] > 0
      - np.isfinite(rate[t])
      - score > 0

    Args:
        om: ObservationMatrices from build_matrices().
        run: int32 run array from compute_run().
        rate: float32 rate array from compute_rate().
        config: EngineConfig.
        window: (start_date_str, end_date_str) in YYYY-MM-DD format, inclusive.

    Returns:
        Flat list of ScoredCandidate records (unsorted, before budget cap).
    """
    start = np.datetime64(window[0], "D")
    end = np.datetime64(window[1], "D")

    candidates: list[ScoredCandidate] = []

    for D in np.arange(start, end + np.timedelta64(1, "D"), dtype="datetime64[D]"):
        D_minus_1 = D - np.timedelta64(1, "D")
        t_arr = np.searchsorted(om.dates, D_minus_1)
        if t_arr >= len(om.dates) or om.dates[t_arr] != D_minus_1:
            continue  # D-1 not in data
        t = int(t_arr)

        score_t = rate[t].astype(np.float64) * run[t].astype(np.float64)
        ok = (
            (run[t] >= config.n_min_run)
            & (om.onhand[t] > 0)
            & np.isfinite(rate[t])
            & (score_t > 0)
        )
        idx = np.where(ok)[0]
        for n in idx:
            candidates.append(
                ScoredCandidate(
                    date=D,
                    store_id=str(om.store[n]),
                    sku_id=str(om.sku[n]),
                    score=float(score_t[n]),
                    run_len=int(run[t, n]),
                    on_hand_last=float(om.onhand[t, n]),
                    rate=float(rate[t, n]),
                )
            )

    return candidates


def build_submission(
    candidates: list[ScoredCandidate],
    config: EngineConfig,
) -> pd.DataFrame:
    """Convert raw candidates into a submission DataFrame.

    Groups by (date, store_id), applies budget cap (top 20 by score desc,
    tie-break sku_id asc), assigns ranks, computes confidence and reason.

    Args:
        candidates: Output of score_all().
        config: EngineConfig.

    Returns:
        DataFrame with columns: date, store_id, sku_id, rank, confidence,
        reason, predicted_type. date column is YYYY-MM-DD strings.
    """
    if not candidates:
        return pd.DataFrame(
            columns=["date", "store_id", "sku_id", "rank", "confidence", "reason", "predicted_type"]
        )

    rows = [
        {
            "date": str(c.date),
            "store_id": c.store_id,
            "sku_id": c.sku_id,
            "_score": c.score,
            "_run_len": c.run_len,
            "_on_hand_last": c.on_hand_last,
            "_rate": c.rate,
        }
        for c in candidates
    ]
    df = pd.DataFrame(rows)

    # Sort by (date, store_id, score desc, sku_id asc) for deterministic output.
    df = df.sort_values(
        ["date", "store_id", "_score", "sku_id"],
        ascending=[True, True, False, True],
        kind="stable",
    )

    out_rows = []
    for (date_str, store_id), group in df.groupby(["date", "store_id"], sort=False):
        top = group.head(config.budget)
        for rank, (_, row) in enumerate(top.iterrows(), start=1):
            score = row["_score"]
            confidence = round(1.0 - math.exp(-score), 4)
            run_len = int(row["_run_len"])
            on_hand = row["_on_hand_last"]
            r = row["_rate"]
            reason = (
                f"No sales for {run_len} recorded days "
                f"(stock shows {on_hand:.0f}; expected ~{r:.1f}/day)"
            )
            out_rows.append({
                "date": date_str,
                "store_id": store_id,
                "sku_id": row["sku_id"],
                "rank": rank,
                "confidence": confidence,
                "reason": reason,
                "predicted_type": "",
            })

    result = pd.DataFrame(
        out_rows,
        columns=["date", "store_id", "sku_id", "rank", "confidence", "reason", "predicted_type"],
    )
    return result
