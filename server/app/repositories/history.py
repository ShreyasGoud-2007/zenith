"""DuckDB-backed reader for canonical Parquet observation history."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Protocol

import duckdb

from app.domain.scope import Scope


@dataclass(frozen=True)
class HistoryObservation:
    """One canonical historical observation row from Parquet."""

    obs_date: date
    store_id: str
    sku_id: str
    units_sold: float | None
    on_hand: float | None
    on_promo: bool
    source: str


class HistoryReader(Protocol):
    """Read-only interface for querying canonical Parquet history via DuckDB."""

    def read_store_history(
        self,
        scope: Scope,
        *,
        store_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HistoryObservation]: ...


class DuckDBHistoryReader:
    """Read-only DuckDB reader over canonical Parquet files in `parquet_dir`."""

    def __init__(self, parquet_dir: Path) -> None:
        self._parquet_dir = parquet_dir

    def read_store_history(
        self,
        scope: Scope,
        *,
        store_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[HistoryObservation]:
        """Read historical store observations from Parquet strictly within `scope`."""
        if not scope.allows_store(store_id):
            return []

        parquet_files = sorted(
            p for p in self._parquet_dir.glob("observations*.parquet") if p.is_file()
        )
        if not parquet_files:
            return []

        file_list = [str(p) for p in parquet_files]
        con = duckdb.connect(":memory:")
        try:
            query = (
                "SELECT date, store_id, sku_id, units_sold, on_hand, on_promo, source "
                "FROM read_parquet(?) "
                "WHERE store_id = ? "
                "AND (CAST(? AS DATE) IS NULL OR date >= CAST(? AS DATE)) "
                "AND (CAST(? AS DATE) IS NULL OR date <= CAST(? AS DATE)) "
                "ORDER BY date ASC, sku_id ASC"
            )
            params: list[Any] = [file_list, store_id, start_date, start_date, end_date, end_date]
            rows = con.execute(query, params).fetchall()
            return [
                HistoryObservation(
                    obs_date=row[0],
                    store_id=str(row[1]),
                    sku_id=str(row[2]),
                    units_sold=float(row[3]) if row[3] is not None else None,
                    on_hand=float(row[4]) if row[4] is not None else None,
                    on_promo=bool(row[5]),
                    source=str(row[6]),
                )
                for row in rows
            ]
        finally:
            con.close()
