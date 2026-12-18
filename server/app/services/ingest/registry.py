"""Schema mapping configuration and pluggable ingest adapter registry."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import pyarrow.parquet as pq
import yaml

from app.services.ingest.safety import SafetyLimits


@dataclass(frozen=True)
class QualityGateLimits:
    """Maximum acceptable error/missing rates before refusing an ingest run."""

    max_quarantine_rate: float = 0.05
    max_missing_day_rate: float = 0.50


@dataclass(frozen=True)
class SchemaMap:
    """Loaded `schema_map.yaml` mapping canonical fields to accepted column aliases."""

    version: int
    limits: SafetyLimits
    quality_gates: QualityGateLimits
    column_aliases: dict[str, tuple[str, ...]]

    def resolve_column(self, canonical_name: str, source_columns: list[str]) -> str | None:
        """Return the matching source column name for `canonical_name`, or None."""
        aliases = self.column_aliases.get(canonical_name, (canonical_name,))
        lower_lookup = {col.strip().lower(): col for col in source_columns}
        for alias in aliases:
            matched = lower_lookup.get(alias.lower())
            if matched is not None:
                return matched
        return None


def default_schema_map_path() -> Path:
    """Return the repository default path to `server/config/schema_map.yaml`."""
    return Path(__file__).resolve().parents[3] / "config" / "schema_map.yaml"


def load_schema_map(path: Path | None = None) -> SchemaMap:
    """Load and validate `schema_map.yaml`."""
    config_path = path if path is not None else default_schema_map_path()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid schema map YAML in {config_path}")

    limits_raw = raw.get("limits", {})
    gates_raw = raw.get("quality_gates", {})
    aliases_raw = raw.get("column_aliases", {})

    aliases: dict[str, tuple[str, ...]] = {}
    for canonical, candidates in aliases_raw.items():
        aliases[str(canonical)] = tuple(str(item) for item in candidates)

    return SchemaMap(
        version=int(raw.get("version", 1)),
        limits=SafetyLimits(
            max_file_bytes=int(limits_raw.get("max_file_bytes", 104_857_600)),
            max_rows=int(limits_raw.get("max_rows", 15_000_000)),
            max_cols=int(limits_raw.get("max_cols", 64)),
            parse_timeout_seconds=float(limits_raw.get("parse_timeout_seconds", 30.0)),
        ),
        quality_gates=QualityGateLimits(
            max_quarantine_rate=float(gates_raw.get("max_quarantine_rate", 0.05)),
            max_missing_day_rate=float(gates_raw.get("max_missing_day_rate", 0.50)),
        ),
        column_aliases=aliases,
    )


class IngestAdapter(Protocol):
    """Extension point for ingesting new file formats or dataset schemas."""

    name: str

    def can_handle(self, detected_format: str, columns: list[str], schema_map: SchemaMap) -> bool:
        """Return True if this adapter supports the sniffed format and header columns."""
        ...

    def iter_rows(
        self,
        path: Path,
        detected_format: str,
        schema_map: SchemaMap,
    ) -> Iterator[tuple[int, dict[str, Any]]]:
        """Yield `(1-based row_number, canonical_field_dict)` without mutating values."""
        ...


class CanonicalTabularAdapter:
    """First adapter reading CSV, TSV, and Parquet files per `docs/DATA_CONTRACT.md`."""

    name = "canonical_tabular_v1"

    def can_handle(self, detected_format: str, columns: list[str], schema_map: SchemaMap) -> bool:
        """Handle any CSV/TSV/Parquet file containing at least date, store_id, and sku_id."""
        if detected_format not in {"csv", "tsv", "parquet"}:
            return False
        required = ("date", "store_id", "sku_id")
        return all(schema_map.resolve_column(col, columns) is not None for col in required)

    def iter_rows(
        self,
        path: Path,
        detected_format: str,
        schema_map: SchemaMap,
    ) -> Iterator[tuple[int, dict[str, Any]]]:
        """Stream rows mapped to canonical field names via `schema_map`."""
        if detected_format == "parquet":
            yield from self._iter_parquet(path, schema_map)
            return

        delimiter = "\t" if detected_format == "tsv" else ","
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            header = next(reader, None)
            if not header:
                return
            mapping = self._build_mapping(header, schema_map)
            for row_idx, raw_values in enumerate(reader, start=1):
                if len(raw_values) != len(header):
                    yield row_idx, {"__malformed_row__": True, "__raw__": raw_values}
                    continue
                record: dict[str, Any] = {}
                for col_idx, raw_col in enumerate(header):
                    canonical = mapping.get(raw_col, raw_col)
                    record[canonical] = raw_values[col_idx]
                yield row_idx, record

    @staticmethod
    def _iter_parquet(path: Path, schema_map: SchemaMap) -> Iterator[tuple[int, dict[str, Any]]]:
        pf = pq.ParquetFile(path)
        header = list(pf.schema_arrow.names)
        mapping = CanonicalTabularAdapter._build_mapping(header, schema_map)
        row_num = 0
        for batch in pf.iter_batches(batch_size=10_000):
            columns_dict = batch.to_pydict()
            batch_len = batch.num_rows
            for i in range(batch_len):
                row_num += 1
                record = {
                    mapping.get(raw_col, raw_col): columns_dict[raw_col][i] for raw_col in header
                }
                yield row_num, record

    @staticmethod
    def _build_mapping(header: list[str], schema_map: SchemaMap) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for canonical in schema_map.column_aliases:
            matched = schema_map.resolve_column(canonical, header)
            if matched is not None:
                mapping[matched] = canonical
        return mapping


class AdapterRegistry:
    """Registry of named ingest adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, IngestAdapter] = {}

    def register(self, adapter: IngestAdapter) -> None:
        """Register an adapter under its unique name."""
        self._adapters[adapter.name] = adapter

    def get(self, name: str) -> IngestAdapter:
        """Fetch a registered adapter by name."""
        if name not in self._adapters:
            raise KeyError(f"Unknown ingest adapter: {name}")
        return self._adapters[name]

    def resolve(
        self, detected_format: str, columns: list[str], schema_map: SchemaMap
    ) -> IngestAdapter:
        """Select the first adapter that can handle the input columns and format."""
        for adapter in self._adapters.values():
            if adapter.can_handle(detected_format, columns, schema_map):
                return adapter
        raise ValueError(
            f"No registered ingest adapter can handle format '{detected_format}' "
            f"with columns {columns}."
        )

    def list_names(self) -> list[str]:
        """Return registered adapter names in registration order."""
        return list(self._adapters.keys())


def create_default_registry() -> AdapterRegistry:
    """Create the default ingest adapter registry."""
    registry = AdapterRegistry()
    registry.register(CanonicalTabularAdapter())
    return registry
