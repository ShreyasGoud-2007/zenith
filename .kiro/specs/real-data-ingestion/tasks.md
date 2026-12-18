# Implementation Plan: Real Data Ingestion

## Overview

Four targeted changes to unblock the ingest pipeline on the official RT-01 data files:

1. Add four missing column aliases to `schema_map.yaml`.
2. Harden `seed_real.py` to skip files that have no matching adapter.
3. Add `on_hand_eod` to `profile.py`'s stock-column detection patterns.
4. Update `docs/DATA_CONTRACT.md` from PROVISIONAL to VERIFIED.

Each task is independently executable and references the exact lines to change.

---

## Tasks

- [x] 1. Fix missing column aliases in `server/config/schema_map.yaml`
  - Open `server/config/schema_map.yaml`.
  - In the `on_hand` alias list (currently ends with `on_hand_qty`), append `- on_hand_eod`.
  - In the `unit_price` alias list (currently ends with `mrp`), append `- unit_price_inr`.
  - In the `unit_margin` alias list (currently ends with `margin`), append `- unit_margin_inr`.
  - After the `unit_margin` block, add a new `unit_cost` key with aliases `- unit_cost` and `- unit_cost_inr`.
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.7_

  - [x] 1.1 Write unit tests for the alias additions
    - Create `server/tests/unit/test_schema_map_aliases.py`.
    - Import `load_schema_map` from `app.services.ingest.registry`.
    - Test that `schema_map.resolve_column("on_hand", ["on_hand_eod"])` returns `"on_hand_eod"`.
    - Test that `schema_map.resolve_column("unit_price", ["unit_price_inr"])` returns `"unit_price_inr"`.
    - Test that `schema_map.resolve_column("unit_margin", ["unit_margin_inr"])` returns `"unit_margin_inr"`.
    - Test that `schema_map.resolve_column("unit_cost", ["unit_cost_inr"])` returns `"unit_cost_inr"`.
    - Test that `schema_map.column_aliases["unit_cost"] == ("unit_cost", "unit_cost_inr")`.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.7_

  - [ ]* 1.2 Write property test: alias resolution preserves values
    - In `test_schema_map_aliases.py`, add a property test using `hypothesis`.
    - Strategy: `st.sampled_from(["on_hand_eod", "unit_price_inr", "unit_margin_inr", "unit_cost_inr"])` to pick an alias; pair it with its canonical name.
    - For each `(canonical, alias)` pair, assert `resolve_column(canonical, [alias])` is not None.
    - Decorate with `@settings(max_examples=100)`.
    - `# Feature: real-data-ingestion, Property 1: alias resolution preserves values`
    - _Requirements: 1.5, 1.6, 4.6_

- [x] 2. Harden `server/cli/seed_real.py` to skip non-observation files
  - Open `server/cli/seed_real.py`.
  - Add `from app.services.ingest.safety import UploadSafetyError` to imports.
  - Replace the bare `outcome = ingest_file(...)` call and its print statement with a try/except block:
    - In `try`: call `ingest_file()`, print `"{file_path.name}: {outcome.status} - {outcome.message}"`, increment `ingested`.
    - In `except UploadSafetyError as exc`: print `"{file_path.name}: skipped - {exc}"`, increment `skipped`.
    - In `except Exception as exc`: print `"{file_path.name}: failed - {exc}"`, increment `failed`.
  - Declare `ingested = skipped = failed = 0` before the loop.
  - After the loop, print `f"\nDone: {ingested} ingested, {skipped} skipped, {failed} failed."`.
  - Change the final `return 0` to `return 0 if failed == 0 else 1`.
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [x] 2.1 Write unit tests for skip behavior
    - Create `server/tests/unit/test_seed_real_skip.py`.
    - Use `unittest.mock.patch` to replace `ingest_file` in `cli.seed_real`.
    - Test: when `ingest_file` raises `UploadSafetyError("no adapter")`, `main()` does not raise.
    - Test: stdout contains the line `"holiday_calendar.csv: skipped - no adapter"`.
    - Test: when `ingest_file` raises for file A but succeeds for file B, file B is still processed.
    - Test: summary line `"Done: 1 ingested, 1 skipped, 0 failed."` appears in stdout.
    - _Requirements: 2.1, 2.3, 2.5_

  - [ ]* 2.2 Write property test: skip coverage over arbitrary error messages
    - In `test_seed_real_skip.py`, add a property test.
    - Strategy: `st.text(min_size=1)` to generate arbitrary error messages.
    - Patch `ingest_file` to raise `UploadSafetyError(message)` for one file.
    - Assert `main()` does not raise for any generated message.
    - `# Feature: real-data-ingestion, Property 3: seed_real skip coverage`
    - _Requirements: 2.4_

  - [ ]* 2.3 Write property test: ingest idempotency
    - In `test_seed_real_skip.py` or a new file `test_ingest_idempotency.py`, use `hypothesis`.
    - Strategy: generate small valid observation CSVs with `st.lists(...)` of `(date_str, store_id, sku_id, units_sold, on_hand_eod, on_promo)` tuples.
    - Run `ingest_file()` twice on the same generated CSV using a tmp SQLite DB.
    - Assert first outcome status is `"completed"` and second is `"skipped_idempotent"`.
    - Assert no new Parquet file is created on the second call.
    - `# Feature: real-data-ingestion, Property 2: ingest idempotency`
    - _Requirements: 4.5_

- [x] 3. Checkpoint — Ensure all unit tests pass
  - Run `cd server && uv run pytest tests/unit/test_schema_map_aliases.py tests/unit/test_seed_real_skip.py tests/unit/test_profile.py -v`.
  - All tests must pass. Ask the user if any test fails.

- [x] 4. Add `on_hand_eod` to stock-column detection in `server/cli/profile.py`
  - Open `server/cli/profile.py`.
  - Locate the `_find_col` call that assigns `stock_col` (around line 118).
  - Current patterns tuple: `(r"^on_hand$", r"^stock$", r"^inventory$", r"stock_qty", r"on_hand_qty")`.
  - Add `r"on_hand_eod"` to the end of the tuple.
  - New call: `_find_col(col_names, (r"^on_hand$", r"^stock$", r"^inventory$", r"stock_qty", r"on_hand_qty", r"on_hand_eod"))`.
  - _Requirements: 3.3, 5.3_

  - [x] 4.1 Write unit test for `on_hand_eod` stock detection
    - In `server/tests/unit/test_profile.py`, add a new test function `test_profile_detects_on_hand_eod_as_stock_col`.
    - Create a temporary CSV with header `date,store_id,sku_id,units_sold,on_hand_eod,on_promo` and 2 data rows.
    - Run `profile_raw_data` on the temp directory.
    - Assert the output markdown contains `**Stock distribution:**` (not the UNKNOWN fallback).
    - _Requirements: 3.3, 5.3_

  - [ ]* 4.2 Write property test: profiler immutability
    - In `server/tests/unit/test_profile.py`, add a property test.
    - Strategy: `st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")), min_size=1)` for column values.
    - Build a valid CSV with 1–3 rows; write to tmp_path; compute SHA-256 before and after `profile_raw_data`.
    - Assert SHA-256 is unchanged.
    - `# Feature: real-data-ingestion, Property 4: profiler immutability`
    - _Requirements: 3.4, 5.4_

  - [ ]* 4.3 Write property test: profiler completeness
    - In `server/tests/unit/test_profile.py`, add a property test.
    - Strategy: `st.integers(min_value=1, max_value=5)` for the number of files; generate that many minimal CSVs.
    - Run `profile_raw_data`; assert each filename appears in the output text.
    - `# Feature: real-data-ingestion, Property 5: profiler completeness`
    - _Requirements: 3.2_

- [x] 5. Checkpoint — Run the full server test suite
  - Run `cd server && uv run pytest -v`.
  - All tests must pass, including the existing `test_profile.py` and `test_ingest.py` tests.
  - Ask the user if any test fails.

- [x] 6. Run `make profile` on `data/raw/` and verify output
  - From the repo root, run `cd server && uv run python -m cli.profile`.
  - Confirm `reports/data_profile.md` is written with status `VERIFIED`.
  - Confirm all 7 CSV files appear in the report.
  - Confirm `on_hand_eod` appears as the stock column for `daily_sales_inventory_sample_2stores.csv`.
  - Confirm no errors are printed to stderr.
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 7. Run `make seed-real` on the 2-store CSV sample and verify output
  - Ensure `DATABASE_URL` is set in `.env` (copy from `.env.example` if needed).
  - Run `cd server && uv run python -m cli.seed_real --actor-user-id test`.
  - Confirm `daily_sales_inventory_sample_2stores.csv` is reported as `completed`.
  - Confirm all other CSV files are reported as `skipped`.
  - Confirm exit code is 0.
  - Confirm a Parquet file `data/parquet/observations_*.parquet` was created.
  - Open the Parquet with DuckDB and run `SELECT COUNT(*) FROM read_parquet('data/parquet/observations_*.parquet') WHERE on_hand IS NULL` — count should be 0.
  - _Requirements: 2.1, 2.2, 4.1, 4.2, 4.3, 4.4_

- [x] 8. Verify `profile.py` correctly profiles `data/parquet/daily_sales_inventory.parquet`
  - Edit `server/cli/profile.py` `main()` temporarily (or run directly) to profile `data/parquet/`.
    _Alternatively_, copy the parquet file into a temp directory and run `profile_raw_data` on it.
  - Confirm the report lists row count 7,970,112.
  - Confirm `on_hand_eod` stock distribution statistics appear.
  - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [x] 9. Update `docs/DATA_CONTRACT.md` to VERIFIED status
  - Open `docs/DATA_CONTRACT.md`.
  - Replace the status line `> **Status:** \`PROVISIONAL\`` with `> **Status:** \`VERIFIED\``.
  - Remove the PROVISIONAL explanation paragraph at the top.
  - In §1 (Provided Files & Usage), mark all 7 CSV files as **Yes** (present) and fill in their purposes.
  - In §2.1 (Daily Store–SKU Observations), replace all `UNKNOWN` source column entries with the confirmed names from the actual files:
    - `date` → `date`
    - `store_id` → `store_id`
    - `sku_id` → `sku_id`
    - `units_sold` → `units_sold`
    - `on_hand` → `on_hand_eod`
    - `on_promo` → `on_promo`
  - Fill in row count (7,970,112 for the full parquet), date range, store count, and SKU count from the profiler output.
  - In §2.2 (Store Metadata), fill in `store_master.csv` confirmed columns: `store_id`, `store_name`, `format`, `size_sqft`, `city`, `state`, `city_tier`, `region`, `opening_date`, `label_split`.
  - In §2.3 (Optional SKU / Financial Attributes), fill in `sku_master.csv` confirmed columns and mark `unit_price_inr`, `unit_margin_inr`, `unit_cost_inr` as available.
  - Add §2.4 (Reference / Label Files) documenting `holiday_calendar.csv`, `promotion_calendar.csv`, `dev_labels.csv`, `dev_truth.csv` with their confirmed columns and an explanation that they are not ingested as observations (missing the `(date, store_id, sku_id)` triple).
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

- [x] 10. Final checkpoint — Run full test suite and confirm no regressions
  - Run `cd server && uv run pytest -v`.
  - Run `cd server && uv run ruff check . && uv run ruff format --check .` to confirm no lint regressions.
  - All tests must pass. Ask the user if any test fails.

---

## Notes

- Tasks marked with `*` are optional property-based tests that can be skipped for a faster path
  to a working MVP; the core unit tests in 1.1, 2.1, and 4.1 are mandatory.
- Task 6 (`make profile`) and task 7 (`make seed-real`) require the real data files in
  `data/raw/` and a configured `DATABASE_URL`. They must be run manually.
- Task 8 (parquet verification) confirms that the alias fix works on the full 7.9 M-row file.
  It is a manual step because `seed_real.py` only reads `data/raw/`.
- Task 9 (DATA_CONTRACT update) depends on the numbers obtained in tasks 6–8.
- The order tasks 1 → 2 → 4 is recommended before running tasks 6–10, to ensure the code
  changes are in place before any manual verification.
- The `hypothesis` library must be installed in the server venv (`uv add --dev hypothesis`).
- Property tests use `@settings(max_examples=100)` as configured in the design document.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "2.1"] },
    { "id": 1, "tasks": ["1.2", "2.2", "4.1"] },
    { "id": 2, "tasks": ["2.3", "4.2", "4.3"] }
  ]
}
```
