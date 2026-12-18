"""Pure NumPy feature computation for the detection engine.

No I/O, no clocks, no network. All inputs are passed explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from engine.config import EngineConfig


@dataclass
class ObservationMatrices:
    """Dense T×N NumPy representation of daily observations.

    Shapes:
        dates:      (T,)    datetime64[D]  — sorted unique dates
        sales:      (T, N)  float32        — units_sold; 0.0 for missing entries
        onhand:     (T, N)  float32        — on_hand; NaN for missing, then ffill'd
        has_record: (T, N)  bool           — True only where a source row existed
        store:      (N,)    object (str)   — store_id for pair n
        sku:        (N,)    object (str)   — sku_id for pair n
    """

    dates: np.ndarray       # (T,)   datetime64[D]
    sales: np.ndarray       # (T, N) float32
    onhand: np.ndarray      # (T, N) float32
    has_record: np.ndarray  # (T, N) bool
    store: np.ndarray       # (N,)   object
    sku: np.ndarray         # (N,)   object


def build_matrices(df: pd.DataFrame) -> ObservationMatrices:
    """Convert a cleaned observations DataFrame into dense T×N NumPy arrays.

    Args:
        df: Cleaned DataFrame with canonical columns:
            date (datetime64), store_id (str), sku_id (str),
            units_sold (float64), on_hand (float64), on_promo (bool).

    Returns:
        ObservationMatrices with dates, sales, onhand, has_record, store, sku arrays.
    """
    # Build sorted date index.
    dates = np.sort(df["date"].to_numpy().astype("datetime64[D]"))
    dates = np.unique(dates)
    T = len(dates)
    date_to_t: dict[np.datetime64, int] = {d: i for i, d in enumerate(dates)}

    # Factorize (store_id, sku_id) pairs into a dense N-index.
    st_codes, st_uniq = pd.factorize(df["store_id"], sort=True)
    sk_codes, sk_uniq = pd.factorize(df["sku_id"], sort=True)
    n_sk = len(sk_uniq)
    pair_raw = st_codes.astype(np.int64) * n_sk + sk_codes.astype(np.int64)
    pair_codes, pair_uniq = pd.factorize(pair_raw, sort=True)
    N = len(pair_uniq)

    store = st_uniq[pair_uniq // n_sk]
    sku = sk_uniq[pair_uniq % n_sk]

    # Map each row to its (t, n) position.
    t_idx = np.array(
        [date_to_t[np.datetime64(d, "D")] for d in df["date"].to_numpy().astype("datetime64[D]")],
        dtype=np.intp,
    )
    n_idx = pair_codes.astype(np.intp)

    # Build sales and onhand matrices.
    sales = np.zeros((T, N), dtype=np.float32)
    onhand = np.full((T, N), np.nan, dtype=np.float32)
    has_record = np.zeros((T, N), dtype=bool)

    sales[t_idx, n_idx] = df["units_sold"].to_numpy(dtype=np.float32, na_value=0.0)
    onhand[t_idx, n_idx] = df["on_hand"].to_numpy(dtype=np.float32, na_value=np.nan)
    has_record[t_idx, n_idx] = True

    # Forward-fill onhand column-wise (last known value carried forward).
    onhand_df = pd.DataFrame(onhand)
    onhand = onhand_df.ffill(axis=0).to_numpy(dtype=np.float32)

    return ObservationMatrices(
        dates=dates,
        sales=sales,
        onhand=onhand,
        has_record=has_record,
        store=np.asarray(store, dtype=object),
        sku=np.asarray(sku, dtype=object),
    )


def compute_run(om: ObservationMatrices) -> np.ndarray:
    """Compute the consecutive silent recorded-day run for every (t, n).

    A silent day is a recorded day (has_record) with units_sold == 0 and on_hand > 0.
    The counter resets to 0 on any recorded reset day (sale > 0 OR on_hand <= 0).
    No-record days and negative-sales days freeze the counter.

    Args:
        om: ObservationMatrices from build_matrices().

    Returns:
        int32 array of shape (T, N).
    """
    T, N = om.sales.shape
    run = np.zeros((T, N), dtype=np.int32)
    r = np.zeros(N, dtype=np.int32)

    for t in range(T):
        is_silent = (
            om.has_record[t]
            & (om.sales[t] == 0)
            & (om.onhand[t] > 0)
        )
        is_reset = om.has_record[t] & (
            (om.sales[t] > 0) | (om.onhand[t] <= 0)
        )
        # Negative-sales rows: has_record is True but neither is_silent nor is_reset fires
        # (sales[t] < 0 → not silent, not > 0 for a sale reset, but on_hand test may still fire).
        # We need to ensure negative sales don't count as a "sale" reset either.
        # Redefine: is_reset only fires on sales > 0 or on_hand <= 0.
        # Negative sales: sales[t] < 0, so sales[t] > 0 is False → is_reset only from on_hand.
        r = np.where(is_reset, np.int32(0), np.where(is_silent, r + np.int32(1), r))
        run[t] = r

    return run


def compute_rate(
    om: ObservationMatrices,
    run: np.ndarray,
    config: EngineConfig,
) -> np.ndarray:
    """Compute the demand rate (mean units_sold over qualifying lookback) for every (t, n).

    The lookback window for day t ends just before the current run started: the 28
    recorded days before run start, excluding days where on_hand <= 0.

    Args:
        om: ObservationMatrices from build_matrices().
        run: int32 run array from compute_run().
        config: EngineConfig with lookback and min_rate_days settings.

    Returns:
        float32 array of shape (T, N); NaN where insufficient qualifying history.
    """
    T, N = om.sales.shape

    # Qualifying-day mask: recorded day with on_hand > 0 and units_sold >= 0.
    qual_mask = (
        om.has_record
        & (om.onhand > 0)
        & (om.sales >= 0)
    )

    # Sales only on qualifying days (non-qualifying days contribute 0 to the sum).
    qual_sales = np.where(qual_mask, om.sales, np.float32(0.0)).astype(np.float64)

    # Cumsums over axis=0 (time), prepend a row of zeros for the offset trick.
    cs_sales = np.vstack([
        np.zeros((1, N), dtype=np.float64),
        np.cumsum(qual_sales, axis=0),
    ])  # shape (T+1, N)  — sum of sales on qualifying days only
    cs_qual = np.vstack([
        np.zeros((1, N), dtype=np.float64),
        np.cumsum(qual_mask.astype(np.float64), axis=0),
    ])  # shape (T+1, N)  — count of qualifying days

    rate = np.full((T, N), np.nan, dtype=np.float32)
    cols = np.arange(N)

    for t in range(T):
        # s_start: index of the first day of the current zero run.
        # run[t] is the length ending at t, so run started at t - run[t] + 1.
        s_start = np.clip(t - run[t] + 1, 0, T)   # shape (N,)

        lo = np.clip(s_start - config.lookback, 0, T)  # shape (N,)

        # Qualifying day count in [lo, s_start).
        q_count = cs_qual[s_start, cols] - cs_qual[lo, cols]  # shape (N,)

        # Sum of sales over qualifying days (use the full window sum; this is an
        # approximation matching the baseline — we count total sales over the span
        # and divide by qualifying days, not by span days).
        s_sum = cs_sales[s_start, cols] - cs_sales[lo, cols]  # shape (N,)

        # Rate: mean over qualifying days; NaN where count < min_rate_days.
        with np.errstate(invalid="ignore", divide="ignore"):
            rt = np.where(q_count >= config.min_rate_days, s_sum / q_count, np.nan)

        rate[t] = rt.astype(np.float32)

    return rate

