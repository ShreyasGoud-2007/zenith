# Design Document: Real Data Ingestion

## Overview

This feature makes three targeted code changes and runs two verification steps to unblock the
ingest pipeline on the official RT-01 data files.

**Code changes:**

1. **`server/config/schema_map.yaml`** — add four missing column aliases (`on_hand_eod`,
   `unit_price_inr`, `unit_margin_inr`, and a new `unit_cost` key with `unit_cost_inr`).
2. **`server/cli/seed_real.py`** — wrap the `ingest_file()` call in a try/except that catches
   `UploadSafetyError`, prints a skip line, and continues to the next file.
3. **`docs/DATA_CONTRACT.md`** — change status from PROVISIONAL to VERIFIED and fill in all
   confirmed column names, types, row counts, and date ranges.

**Verification steps (run in order):**

4. `make profile` — profiles all files in `data/raw/` to confirm column names.
5. `make seed-real` with `--actor-user-id test` — ingests the 2-store CSV, skips
   non-observation files, writes canonical Parquet output.

No changes are needed in `profile.py`. The profiler's `_find_col` function already finds
`on_hand_eod` via its regex `r"on_hand_qty"` does NOT match, but the broader regex
`r"^on_hand$"` does not match `on_hand_eod` either. The profiler will still run cleanly
(no crash) on a file with `on_hand_eod`; it simply won't compute stock distribution for that
column unless we add `on_hand_eod` to the stock pattern. We therefore add `on_hand_eod` to the
profiler's stock-column search patterns so that distribution statistics are computed and appear
in `reports/data_profile.md`.

The full parquet file lives in `data/parquet/`, not `data/raw/`, so `seed_real.py` will not
attempt to ingest it (it only reads `data/raw/`). Verification against the parquet file means
running `profile.py` with the parquet directory path, which is confirmed by inspecting the
Makefile `profile` target.

---

## Architecture

The feature touches only the data-ingestion layer. No engine, API, or web changes are needed.

```
data/raw/*.csv          ──►  seed_real.py  ──►  ingest_file()  ──►  data/parquet/observations_*.parquet
                                │                    │
                           catches                schema_map.yaml
                        UploadSafetyError         (aliases fixed)
                                │
                           skip + log

data/raw/*.csv          ──►  profile.py  ──►  reports/data_profile.md
data/parquet/*.parquet  ──►  profile.py  ──►  reports/data_profile.md
```

The dependency chain:

```
schema_map.yaml fix  →  alias resolution works  →  seed_real ingest succeeds
seed_real.py fix     →  non-observation files skipped  →  seed_real completes
profile.py fix       →  on_hand_eod recognized as stock column  →  full distribution stats
```

---

## Components and Interfaces

### Component 1: `server/config/schema_map.yaml`

**Current state:**
```yaml
on_hand:
  - on_hand
  - stock
  - inventory
  - stock_qty
  - on_hand_qty
unit_price:
  - unit_price
  - price
  - mrp
unit_margin:
  - unit_margin
  - margin
# no unit_cost key exists
```

**Required state:**
```yaml
on_hand:
  - on_hand
  - stock
  - inventory
  - stock_qty
  - on_hand_qty
  - on_hand_eod       # actual column in both CSV and parquet
unit_price:
  - unit_price
  - price
  - mrp
  - unit_price_inr    # actual column in sku_master.csv
unit_margin:
  - unit_margin
  - margin
  - unit_margin_inr   # actual column in sku_master.csv
unit_cost:            # new canonical key
  - unit_cost
  - unit_cost_inr     # actual column in sku_master.csv
```

The `load_schema_map()` function in `registry.py` reads this file verbatim and stores aliases as
`tuple[str, ...]`. The `resolve_column()` method does a case-insensitive lookup, so adding the
lowercase alias is sufficient.

### Component 2: `server/cli/seed_real.py`

**Current flow:**
```python
for file_path in files:
    outcome = ingest_file(file_path, ...)   # crashes on UploadSafetyError
    print(f"{file_path.name}: {outcome.status} - {outcome.message}")
```

`ingest_file()` calls `registry.resolve()` which raises `UploadSafetyError` (a subclass of
`ValueError`) when no adapter matches. This propagates uncaught and aborts the loop.

**Required flow:**
```python
ingested = skipped = failed = 0

for file_path in files:
    try:
        outcome = ingest_file(file_path, ...)
        print(f"{file_path.name}: {outcome.status} - {outcome.message}")
        ingested += 1
    except UploadSafetyError as exc:
        print(f"{file_path.name}: skipped - {exc}")
        skipped += 1
    except Exception as exc:
        print(f"{file_path.name}: failed - {exc}")
        failed += 1

print(f"\nDone: {ingested} ingested, {skipped} skipped, {failed} failed.")
return 0 if failed == 0 else 1
```

`UploadSafetyError` must be imported from `app.services.ingest.safety`.

The existing import of `ingest_file` from `app.services.ingest.pipeline` already has access
to `UploadSafetyError` via `app.services.ingest` package (check `__init__.py`).

### Component 3: `server/cli/profile.py`

The `_find_col` function uses these patterns for the stock column:

```python
stock_col = _find_col(
    col_names,
    (r"^on_hand$", r"^stock$", r"^inventory$", r"stock_qty", r"on_hand_qty"),
)
```

`on_hand_eod` matches neither `^on_hand$` (anchored) nor `on_hand_qty` nor `stock_qty`.
Adding `r"on_hand"` as a pattern would also match `on_hand` itself, which is correct. The
simplest fix is to add `r"on_hand"` (unanchored) which covers both `on_hand` and `on_hand_eod`:

```python
stock_col = _find_col(
    col_names,
    (r"^on_hand$", r"^stock$", r"^inventory$", r"stock_qty", r"on_hand_qty", r"on_hand_eod"),
)
```

Adding the explicit `on_hand_eod` pattern is cleaner and avoids any risk of unintended matches.

### Component 4: `docs/DATA_CONTRACT.md`

Replace the PROVISIONAL status block with VERIFIED, and fill in §2.1 through §2.3 with the
actual column names, types, row counts, and date ranges discovered during profiling. Add a §2.4
covering the reference files (`holiday_calendar`, `promotion_calendar`, `dev_labels`,
`dev_truth`) with an explanation of why they are not ingested as observations.

---

## Data Models

No schema migrations or new domain models are required. The canonical Parquet schema is
unchanged:

```python
CANONICAL_ARROW_SCHEMA = pa.schema([
    ("date",          pa.date32()),
    ("store_id",      pa.string()),
    ("sku_id",        pa.string()),
    ("units_sold",    pa.float64()),
    ("on_hand",       pa.float64()),   # populated from on_hand_eod via alias
    ("on_promo",      pa.bool_()),
    ("source",        pa.string()),
    ("ingest_run_id", pa.string()),
])
```

### Column mapping table (observations file)

| Source column | Canonical field | Notes |
|---|---|---|
| `date` | `date` | Already resolves |
| `store_id` | `store_id` | Already resolves |
| `sku_id` | `sku_id` | Already resolves |
| `units_sold` | `units_sold` | Already resolves |
| `on_hand_eod` | `on_hand` | **Requires alias fix** |
| `on_promo` | `on_promo` | Already resolves |

### Column mapping table (sku_master.csv)

| Source column | Canonical field | Notes |
|---|---|---|
| `sku_id` | `sku_id` | Already resolves |
| `sku_name` | `sku_name` | Already resolves |
| `category` | `category` | Already resolves |
| `unit_price_inr` | `unit_price` | **Requires alias fix** |
| `unit_margin_inr` | `unit_margin` | **Requires alias fix** |
| `unit_cost_inr` | `unit_cost` | **Requires new key** |

### Files that cannot be ingested as observations

| File | Missing from required triple | Disposition |
|---|---|---|
| `holiday_calendar.csv` | `store_id`, `sku_id` | Skipped with log message |
| `promotion_calendar.csv` | `date`, `store_id`, `sku_id` (direct) | Skipped |
| `dev_labels.csv` | `date` | Skipped |
| `dev_truth.csv` | Technically has all three, but is a label file | Handled gracefully |
| `sku_master.csv` | `date` | Skipped |
| `store_master.csv` | `date`, `sku_id` | Skipped |

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of
a system — essentially, a formal statement about what the system should do. Properties serve as
the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Alias resolution preserves values

*For any* source column header list that contains a recognized alias for a canonical field, and
*for any* valid value in that source column, the pipeline SHALL map that value to the canonical
field without alteration.

**Validates: Requirements 1.5, 1.6, 4.6**

### Property 2: Ingest idempotency

*For any* file that has been successfully ingested (status `completed`), re-ingesting the same
file SHALL return `skipped_idempotent` and SHALL NOT create a new Parquet output file or new
database records.

**Validates: Requirements 4.5**

### Property 3: Seed_Real skip coverage

*For any* file in `data/raw/` whose column set does not satisfy `CanonicalTabularAdapter.can_handle()`,
Seed_Real SHALL catch the resulting `UploadSafetyError`, print a skip line, and continue
processing the remaining files without propagating the exception.

**Validates: Requirements 2.1, 2.4**

### Property 4: Profiler immutability

*For any* set of tabular files in a directory, profiling that directory SHALL NOT modify the
content or modification time of any file in the directory.

**Validates: Requirements 3.4, 5.4**

### Property 5: Profiler completeness

*For any* directory containing N tabular files, the profiler output SHALL include the filename
and SHA-256 of all N files.

**Validates: Requirements 3.2**

---

## Error Handling

### UploadSafetyError in seed_real.py

**Current behavior:** propagates uncaught, terminates the process.

**Required behavior:** caught, file name and message printed as a skip, loop continues.

**Scope:** Only `UploadSafetyError` is caught as a known skip condition. Other exceptions
(e.g. database connection errors, `QualityGateError`) are caught separately as `failed` and
printed, but still increment the `failed` counter. The exit code is 0 only if `failed == 0`.

This matches the principle of least surprise: quality gate failures are real problems
that should not be silently swallowed along with no-adapter skips.

### QualityGateError in seed_real.py

`QualityGateError` is raised by `ingest_file()` when the quarantine or missing-day rate exceeds
configured thresholds. It is a `ValueError` but is not an `UploadSafetyError`. It should be
caught by the generic `Exception` handler, logged as `failed`, and NOT stop the loop.

### Schema_Map YAML errors

`load_schema_map()` already raises `ValueError` on a malformed YAML structure. No change needed.

### profile.py exceptions

`profile.py` runs DuckDB queries inside a `try/finally` that closes the connection. DuckDB
already handles malformed files by raising `duckdb.Error`. The profiler does not currently
handle per-file errors gracefully — if one file fails the whole batch fails. This is acceptable
for the current scope since all seven files are well-formed.

---

## Testing Strategy

This feature is primarily a configuration fix and a small defensive code change. Property-based
testing applies to the alias resolution logic, the skip-on-error behavior, and the profiler's
immutability guarantee.

### Unit tests (new, in `server/tests/unit/`)

**`test_schema_map_aliases.py`** — fast, no I/O:

- Assert `on_hand_eod` resolves to `on_hand` via `schema_map.resolve_column()`.
- Assert `unit_price_inr` resolves to `unit_price`.
- Assert `unit_margin_inr` resolves to `unit_margin`.
- Assert `unit_cost_inr` resolves to `unit_cost`.
- Assert the `unit_cost` key exists with the tuple `('unit_cost', 'unit_cost_inr')`.

**`test_seed_real_skip.py`** — mocks `ingest_file`, no real I/O:

- When `ingest_file` raises `UploadSafetyError`, the main loop should not propagate it.
- The skip message format `<filename>: skipped - <reason>` should appear in stdout.
- After a skip, the loop should continue and process the next file.
- Final summary line should be printed.

**`test_profile_stock_col.py`** — uses `tmp_path`, no real data files:

- Create a CSV with `on_hand_eod` column; run `profile_raw_data`; verify `stock_distribution`
  is populated (not None) in the output markdown.

### Property-based tests (new, using `hypothesis`, in `server/tests/unit/`)

**Property 1 — alias resolution (test in `test_schema_map_aliases.py`):**

Using `hypothesis.strategies.lists(st.sampled_from(all_known_aliases))`, generate header
lists that contain one of the target aliases, and verify `resolve_column()` returns non-None.

**Property 2 — ingest idempotency (test in `test_seed_real_skip.py`):**

Generate arbitrary CSV content (valid observation rows), ingest once, assert status `completed`,
ingest again, assert status `skipped_idempotent` with no new Parquet files.

**Property 3 — skip coverage (test in `test_seed_real_skip.py`):**

Using `hypothesis` to generate arbitrary exception messages, verify that seed_real's loop
handles any `UploadSafetyError` without propagating.

**Property 4 — profiler immutability (test in `test_profile.py` extension):**

Generate a temporary directory with one CSV file, capture SHA-256 before and after profiling,
assert unchanged.

**Property 5 — profiler completeness (test in `test_profile.py` extension):**

Generate N tabular files (1–5) in a temp dir; run `profile_raw_data`; verify all N filenames
appear in the output text.

### Existing tests that must continue passing

- `server/tests/unit/test_profile.py::test_profile_reads_csv_fixture_and_writes_all_fields`
- `server/tests/unit/test_profile.py::test_profile_handles_empty_raw_dir_provisionally`
- `server/tests/integration/test_ingest.py` — all existing integration tests use
  `_relaxed_schema()` which loads `schema_map.yaml` and copies its aliases; the alias additions
  are backward-compatible and will not break any existing test.

### Hypothesis configuration

Each property test should run a minimum of 100 examples:

```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=100)
@given(...)
def test_property_N(...):
    ...
```

Tag format: `# Feature: real-data-ingestion, Property N: <property_text>`

### Manual verification steps (not automated)

These steps require the real data files and must be run manually:

1. **`make profile`** — run from repo root with `data/raw/` containing the 7 CSV files.
   Expected: `reports/data_profile.md` written, status VERIFIED, all 7 files listed.

2. **`make seed-real` (2-store CSV)** — set `DATABASE_URL` in `.env`, then run:
   ```
   cd server && uv run python -m cli.seed_real --actor-user-id test
   ```
   Expected: `daily_sales_inventory_sample_2stores.csv` ingested with status `completed`,
   all other files reported as `skipped`, exit code 0.

3. **Verify parquet output** — open `data/parquet/observations_<run_id>.parquet` with DuckDB
   and confirm `COUNT(*) FILTER (WHERE on_hand IS NULL)` returns 0.

4. **`make profile` (parquet verification)** — profile `data/parquet/` to confirm row count
   7,970,112 and that `on_hand_eod` stock distribution is computed.
