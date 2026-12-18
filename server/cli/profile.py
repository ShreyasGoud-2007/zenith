"""Read-only DuckDB profiler for files in `data/raw/`."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb

TABULAR_EXTENSIONS = {".csv", ".tsv", ".parquet", ".pq"}
NUMERIC_TYPES = {
    "TINYINT",
    "SMALLINT",
    "INTEGER",
    "BIGINT",
    "HUGEINT",
    "UTINYINT",
    "USMALLINT",
    "UINTEGER",
    "UBIGINT",
    "FLOAT",
    "DOUBLE",
    "DECIMAL",
}
DATE_TYPES = {"DATE", "TIMESTAMP", "TIMESTAMP_NS", "TIMESTAMP_MS", "TIMESTAMP_S", "TIMESTAMPTZ"}


@dataclass(frozen=True)
class FileProfile:
    """Profiling summary for one tabular data file."""

    name: str
    sha256: str
    row_count: int
    columns: list[tuple[str, str]]
    date_range: tuple[str, str] | None
    store_count: int | None
    sku_count: int | None
    grain: str
    zero_sale_rows: int | None
    duplicate_key_rows: int | None
    negative_counts: dict[str, int]
    stock_distribution: dict[str, float] | None
    zero_stock_share: float | None
    promotion_coverage: float | None
    store_attributes: dict[str, int]
    has_price: bool
    has_cost: bool
    has_category: bool
    has_location: bool
    is_label_file: bool
    label_summary: str | None


def _sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of a file read in 1 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _quote_ident(name: str) -> str:
    """Safely quote a DuckDB SQL identifier derived from file metadata."""
    return '"' + name.replace('"', '""') + '"'


def _find_col(columns: list[str], patterns: tuple[str, ...]) -> str | None:
    """Find the first column whose lowercased name matches any regex pattern."""
    for pat in patterns:
        regex = re.compile(pat)
        for col in columns:
            if regex.search(col.lower()):
                return col
    return None


def _is_numeric_type(type_name: str) -> bool:
    """Return True if a DuckDB type string represents a numeric column."""
    base = type_name.split("(", 1)[0].upper()
    return base in NUMERIC_TYPES


def _is_date_type(type_name: str) -> bool:
    """Return True if a DuckDB type string represents a date or timestamp."""
    return type_name.split("(", 1)[0].upper() in DATE_TYPES


def _open_relation(con: duckdb.DuckDBPyConnection, path: Path) -> duckdb.DuckDBPyRelation:
    """Open a CSV, TSV, or Parquet file as a read-only DuckDB relation."""
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        return con.read_parquet(str(path))
    if suffix == ".tsv":
        return con.read_csv(str(path), delimiter="\t", header=True)
    return con.read_csv(str(path), header=True)


def _first_row(rel: duckdb.DuckDBPyRelation, expr: str) -> tuple[Any, ...] | None:
    """Evaluate an aggregate expression on a DuckDB relation and return the first row."""
    rows = rel.aggregate(expr).limit(1).fetchall()
    return rows[0] if rows else None


def _scalar_int(rel: duckdb.DuckDBPyRelation, expr: str) -> int:
    """Evaluate a single integer aggregate expression on a DuckDB relation."""
    row = _first_row(rel, expr)
    if row is None or row[0] is None:
        return 0
    return int(row[0])


def _profile_tabular_file(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    sha256: str,
) -> FileProfile:
    """Compute all required profile metrics for one CSV/TSV/Parquet file."""
    rel = _open_relation(con, path)
    col_names = list(rel.columns)
    col_types = [str(t) for t in rel.types]
    columns = list(zip(col_names, col_types, strict=True))
    row_count = _scalar_int(rel, "COUNT(*)")

    date_col = _find_col(col_names, (r"^date$", r"_date$", r"day", r"dt$"))
    if date_col is None:
        for col, ctype in columns:
            if _is_date_type(ctype):
                date_col = col
                break

    date_range: tuple[str, str] | None = None
    if date_col is not None and row_count > 0:
        q_date = _quote_ident(date_col)
        bounds = _first_row(rel, f"MIN({q_date}), MAX({q_date})")
        if bounds is not None and bounds[0] is not None and bounds[1] is not None:
            date_range = (str(bounds[0]), str(bounds[1]))

    store_col = _find_col(col_names, (r"^store_id$", r"^store$", r"store_code"))
    sku_col = _find_col(col_names, (r"^sku_id$", r"^sku$", r"^item_id$", r"^product_id$"))
    sales_col = _find_col(
        col_names,
        (r"^sales$", r"^units_sold$", r"^qty_sold$", r"sales_qty", r"sold_units"),
    )
    stock_col = _find_col(
        col_names,
        (r"^on_hand$", r"^stock$", r"^inventory$", r"stock_qty", r"on_hand_qty", r"on_hand_eod"),
    )
    promo_col = _find_col(col_names, (r"promo", r"promotion", r"discount"))
    label_col = _find_col(col_names, (r"phantom", r"label", r"target", r"^is_.*"))

    store_count = (
        _scalar_int(rel, f"COUNT(DISTINCT {_quote_ident(store_col)})")
        if store_col is not None
        else None
    )
    sku_count = (
        _scalar_int(rel, f"COUNT(DISTINCT {_quote_ident(sku_col)})")
        if sku_col is not None
        else None
    )

    key_cols = [c for c in (date_col, store_col, sku_col) if c is not None]
    duplicate_key_rows: int | None = None
    grain = "UNKNOWN"
    if key_cols:
        if row_count == 0:
            duplicate_key_rows = 0
        else:
            quoted_keys = ", ".join(_quote_ident(c) for c in key_cols)
            distinct_keys = _scalar_int(rel, f"COUNT(DISTINCT ({quoted_keys}))")
            duplicate_key_rows = max(0, row_count - distinct_keys)
        grain = f"One row per ({', '.join(key_cols)})"

    zero_sale_rows: int | None = None
    if sales_col is not None:
        q_sales = _quote_ident(sales_col)
        zero_sale_rows = _scalar_int(rel, f"COUNT(*) FILTER (WHERE {q_sales} = 0)")

    negative_counts: dict[str, int] = {}
    for col, ctype in columns:
        if _is_numeric_type(ctype):
            q_col = _quote_ident(col)
            neg = _scalar_int(rel, f"COUNT(*) FILTER (WHERE {q_col} < 0)")
            if neg > 0:
                negative_counts[col] = neg

    stock_distribution: dict[str, float] | None = None
    zero_stock_share: float | None = None
    if stock_col is not None and row_count > 0:
        q_stock = _quote_ident(stock_col)
        stats = _first_row(
            rel,
            f"MIN({q_stock}), "
            f"QUANTILE_CONT({q_stock}, 0.25), "
            f"MEDIAN({q_stock}), "
            f"QUANTILE_CONT({q_stock}, 0.75), "
            f"MAX({q_stock}), "
            f"AVG({q_stock}), "
            f"COUNT(*) FILTER (WHERE {q_stock} = 0)",
        )
        if stats is not None and stats[0] is not None:
            stock_distribution = {
                "min": float(stats[0]),
                "p25": float(stats[1]),
                "median": float(stats[2]),
                "p75": float(stats[3]),
                "max": float(stats[4]),
                "mean": float(stats[5]),
            }
            zero_stock_share = float(stats[6]) / float(row_count)

    promotion_coverage: float | None = None
    if promo_col is not None and row_count > 0:
        q_promo = _quote_ident(promo_col)
        promo_type = dict(columns)[promo_col]
        if _is_numeric_type(promo_type):
            active = _scalar_int(rel, f"COUNT(*) FILTER (WHERE {q_promo} > 0)")
        elif promo_type.upper() == "BOOLEAN":
            active = _scalar_int(rel, f"COUNT(*) FILTER (WHERE {q_promo} IS TRUE)")
        else:
            active = _scalar_int(
                rel,
                f"COUNT(*) FILTER (WHERE {q_promo} IS NOT NULL "
                f"AND TRIM(CAST({q_promo} AS VARCHAR)) <> '')",
            )
        promotion_coverage = float(active) / float(row_count)

    store_attributes: dict[str, int] = {}
    if store_col is not None:
        excluded = {date_col, store_col, sku_col, sales_col, stock_col, promo_col, label_col}
        for col, ctype in columns:
            if col in excluded:
                continue
            if not _is_date_type(ctype) and (
                "store" in path.stem.lower() or not _is_numeric_type(ctype)
            ):
                store_attributes[col] = _scalar_int(rel, f"COUNT(DISTINCT {_quote_ident(col)})")

    lower_cols = [c.lower() for c in col_names]
    has_price = any("price" in c or "mrp" in c for c in lower_cols)
    has_cost = any("cost" in c or "margin" in c for c in lower_cols)
    has_category = any("category" in c or "dept" in c or "class" in c for c in lower_cols)
    has_location = any(
        "aisle" in c or "shelf" in c or "location" in c or "bin" in c for c in lower_cols
    )

    is_label_file = "label" in path.stem.lower() or label_col is not None
    label_summary: str | None = None
    if is_label_file and label_col is not None:
        q_label = _quote_ident(label_col)
        distinct_lbls = _scalar_int(rel, f"COUNT(DISTINCT {q_label})")
        label_summary = (
            f"label column `{label_col}` ({distinct_lbls} distinct values, {row_count} rows)"
        )
    elif is_label_file:
        label_summary = f"filename suggests labels ({row_count} rows, {len(col_names)} columns)"

    return FileProfile(
        name=path.name,
        sha256=sha256,
        row_count=row_count,
        columns=columns,
        date_range=date_range,
        store_count=store_count,
        sku_count=sku_count,
        grain=grain,
        zero_sale_rows=zero_sale_rows,
        duplicate_key_rows=duplicate_key_rows,
        negative_counts=negative_counts,
        stock_distribution=stock_distribution,
        zero_stock_share=zero_stock_share,
        promotion_coverage=promotion_coverage,
        store_attributes=store_attributes,
        has_price=has_price,
        has_cost=has_cost,
        has_category=has_category,
        has_location=has_location,
        is_label_file=is_label_file,
        label_summary=label_summary,
    )


def _render_provisional_report(
    non_data_files: list[tuple[str, str]],
    problem_statement_exists: bool,
) -> str:
    """Render a provisional data profile report when `data/raw/` has no datasets."""
    lines = [
        "# Phantom Radar - Data Profile Report",
        "",
        "> **Status:** `PROVISIONAL` - `data/raw/` contains no tabular data files.",
        "",
        "## 1. Files Found in `data/raw/`",
        "",
    ]
    if non_data_files:
        lines.append("| File | SHA-256 |")
        lines.append("|---|---|")
        for name, sha in non_data_files:
            lines.append(f"| `{name}` | `{sha}` |")
    else:
        lines.append("No raw data files or `evaluate.py` found in `data/raw/` (only `.gitkeep`).")

    ps_status = (
        "Present (`docs/problem_statement.md`)"
        if problem_statement_exists
        else "Missing (`docs/problem_statement.md` absent; using `README.md` and `ARCHITECTURE.md`)"
    )
    rerun = "Re-run `make profile` on real files"
    lines.extend(
        [
            "",
            f"- **Problem statement file:** {ps_status}",
            "",
            "## 2. Profile Summary (Unverified / `UNKNOWN` Until Official Data Arrives)",
            "",
            "| Field | Value | Resolution |",
            "|---|---|---|",
            f"| Files found | None (0 tabular files) | Add RT-01 files to `data/raw/` & {rerun} |",
            f"| Row counts | `UNKNOWN` | {rerun} |",
            f"| Column names and types | `UNKNOWN` | {rerun} |",
            f"| Date range | `UNKNOWN` (~18 months in `README.md` §1) | {rerun} |",
            f"| Number of stores | `UNKNOWN` (~25 in `README.md` §1) | {rerun} |",
            f"| Number of SKUs | `UNKNOWN` (~800 in `README.md` §1) | {rerun} |",
            f"| Grain | `UNKNOWN` (daily store-SKU in `README.md` §1) | {rerun} |",
            f"| Zero-sale days (rows vs missing) | `UNKNOWN` | {rerun} |",
            f"| Duplicate keys | `UNKNOWN` | {rerun} |",
            f"| Negative values | `UNKNOWN` | {rerun} |",
            f"| Stock distribution | `UNKNOWN` | {rerun} |",
            f"| Share of rows with stock = 0 | `UNKNOWN` | {rerun} |",
            f"| Promotion coverage | `UNKNOWN` | {rerun} |",
            f"| Store attributes & cardinalities | `UNKNOWN` | {rerun} |",
            f"| Price / cost / category / location columns | `UNKNOWN` | {rerun} |",
            f"| Label-file shape | `UNKNOWN` (~3% labelled in `README.md` §1) | {rerun} |",
            "",
            "## 3. What the Problem Statement & Repo Spec Imply (Unverified)",
            "",
            "- **Scale (`README.md` §1):** ~800 SKUs x ~25 stores x ~18 months of daily data.",
            (
                "- **Expected file domains (`ARCHITECTURE.md` §2, `README.md` §2.1):** "
                "sales, stock/on-hand, promotions, store metadata, plus organisers' `evaluate.py`."
            ),
            (
                "- **Evaluation rule (`README.md` §1):** Precision@20 per store-day "
                "(plus recall) on ~3% hidden labels; "
                "stretch (`phantom` / `misplaced` / `delisted`)."
            ),
            (
                "- **Critical invariants (`README.md` §4.1-4.2):** missing rows stay *no record* "
                "(not zero), `on_hand <= 0` is stock-out (not phantom), negative sales are returns."
            ),
            "",
        ]
    )
    return "\n".join(lines)


def _render_verified_report(
    profiles: list[FileProfile],
    other_files: list[tuple[str, str]],
) -> str:
    """Render a full Markdown profile report for discovered tabular files."""
    lines = [
        "# Phantom Radar - Data Profile Report",
        "",
        (
            f"> **Status:** `VERIFIED` - Profiled {len(profiles)} tabular file(s) "
            "in `data/raw/` using DuckDB (read-only)."
        ),
        "",
        "## 1. Files Found & SHA-256 Fingerprints",
        "",
        "| File | Rows | Columns | SHA-256 |",
        "|---|---:|---:|---|",
    ]
    for prof in profiles:
        lines.append(
            f"| `{prof.name}` | {prof.row_count:,} | {len(prof.columns)} | `{prof.sha256}` |"
        )
    for name, sha in other_files:
        lines.append(f"| `{name}` (non-tabular) | - | - | `{sha}` |")

    any_price = any(p.has_price for p in profiles)
    any_cost = any(p.has_cost for p in profiles)
    any_category = any(p.has_category for p in profiles)
    any_location = any(p.has_location for p in profiles)
    label_profiles = [p for p in profiles if p.is_label_file]
    label_desc = (
        ", ".join(p.label_summary or p.name for p in label_profiles)
        if label_profiles
        else "None detected"
    )

    lines.extend(
        [
            "",
            "## 2. Cross-File Feature Availability",
            "",
            f"- **Price column present:** {'Yes' if any_price else 'No'}",
            f"- **Cost/margin column present:** {'Yes' if any_cost else 'No'}",
            f"- **Category column present:** {'Yes' if any_category else 'No'}",
            f"- **Location/shelf column present:** {'Yes' if any_location else 'No'}",
            f"- **Label-file shape:** {label_desc}",
            "",
            "## 3. Per-File Details",
            "",
        ]
    )

    for prof in profiles:
        lines.append(f"### `{prof.name}`")
        lines.append("")
        lines.append(f"- **Row count:** {prof.row_count:,}")
        lines.append(f"- **Grain:** {prof.grain}")
        lines.append(
            f"- **Date range:** {prof.date_range[0]} to {prof.date_range[1]}"
            if prof.date_range is not None
            else "- **Date range:** `UNKNOWN` (no date column detected)"
        )
        lines.append(
            f"- **Stores:** {prof.store_count:,}"
            if prof.store_count is not None
            else "- **Stores:** `UNKNOWN` (no store column detected)"
        )
        lines.append(
            f"- **SKUs:** {prof.sku_count:,}"
            if prof.sku_count is not None
            else "- **SKUs:** `UNKNOWN` (no SKU column detected)"
        )
        lines.append(
            f"- **Zero-sale rows:** {prof.zero_sale_rows:,} (present as explicit rows)"
            if prof.zero_sale_rows is not None
            else "- **Zero-sale rows:** `UNKNOWN` (no sales column detected)"
        )
        lines.append(
            f"- **Duplicate key rows:** {prof.duplicate_key_rows:,}"
            if prof.duplicate_key_rows is not None
            else "- **Duplicate key rows:** `UNKNOWN`"
        )
        if prof.negative_counts:
            neg_desc = ", ".join(f"`{col}`: {cnt:,}" for col, cnt in prof.negative_counts.items())
            lines.append(f"- **Negative values:** {neg_desc}")
        else:
            lines.append("- **Negative values:** 0 across numeric columns")

        if prof.stock_distribution is not None:
            sd = prof.stock_distribution
            lines.append(
                f"- **Stock distribution:** min={sd['min']:.2f}, p25={sd['p25']:.2f}, "
                f"median={sd['median']:.2f}, p75={sd['p75']:.2f}, "
                f"max={sd['max']:.2f}, mean={sd['mean']:.2f}"
            )
        else:
            lines.append("- **Stock distribution:** `UNKNOWN` (no stock column detected)")

        lines.append(
            f"- **Share of rows with stock = 0:** {prof.zero_stock_share:.4%}"
            if prof.zero_stock_share is not None
            else "- **Share of rows with stock = 0:** `UNKNOWN`"
        )
        lines.append(
            f"- **Promotion coverage:** {prof.promotion_coverage:.4%}"
            if prof.promotion_coverage is not None
            else "- **Promotion coverage:** `UNKNOWN` (no promotion column detected)"
        )
        if prof.store_attributes:
            attrs = ", ".join(f"`{k}` ({v:,})" for k, v in prof.store_attributes.items())
            lines.append(f"- **Store/attribute cardinalities:** {attrs}")
        else:
            lines.append("- **Store/attribute cardinalities:** None detected")

        lines.append("")
        lines.append("| Column | DuckDB Type |")
        lines.append("|---|---|")
        for col_name, col_type in prof.columns:
            lines.append(f"| `{col_name}` | `{col_type}` |")
        lines.append("")

    return "\n".join(lines)


def profile_raw_data(
    raw_dir: Path,
    output_path: Path,
    problem_statement_path: Path | None = None,
) -> Path:
    """Profile all raw files in `raw_dir` using DuckDB and write `output_path`.

    Invariants:
        Never modifies or deletes any file in `raw_dir`.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    all_files = sorted(p for p in raw_dir.iterdir() if p.is_file() and p.name != ".gitkeep")
    tabular_files = [p for p in all_files if p.suffix.lower() in TABULAR_EXTENSIONS]
    other_files = [
        (p.name, _sha256_file(p)) for p in all_files if p.suffix.lower() not in TABULAR_EXTENSIONS
    ]

    if not tabular_files:
        ps_exists = problem_statement_path is not None and problem_statement_path.is_file()
        report = _render_provisional_report(other_files, ps_exists)
        output_path.write_text(report, encoding="utf-8")
        return output_path

    con = duckdb.connect(":memory:")
    try:
        profiles = [
            _profile_tabular_file(con, file_path, _sha256_file(file_path))
            for file_path in tabular_files
        ]
    finally:
        con.close()

    report = _render_verified_report(profiles, other_files)
    output_path.write_text(report, encoding="utf-8")
    return output_path


def main() -> int:
    """CLI entrypoint for `make profile`."""
    repo_root = Path(__file__).resolve().parents[2]
    raw_dir = repo_root / "data" / "raw"
    output_path = repo_root / "reports" / "data_profile.md"
    problem_statement_path = repo_root / "docs" / "problem_statement.md"

    written = profile_raw_data(raw_dir, output_path, problem_statement_path)
    print(f"Wrote data profile report to {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
