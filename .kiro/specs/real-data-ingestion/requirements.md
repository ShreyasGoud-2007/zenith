# Requirements Document

## Introduction

The `real-data-ingestion` feature aligns the ingest pipeline with the actual columns present in the
official RT-01 data files, makes `seed_real.py` resilient against files that cannot be ingested as
observation data, verifies the full pipeline end-to-end first on the 2-store CSV sample and then
against the full parquet file, and updates `docs/DATA_CONTRACT.md` from PROVISIONAL to VERIFIED.

The four concrete changes are:

1. Add four missing column aliases to `server/config/schema_map.yaml` so that `on_hand_eod`,
   `unit_price_inr`, `unit_margin_inr`, and `unit_cost_inr` resolve correctly during ingest.
2. Harden `server/cli/seed_real.py` to skip files that have no matching ingest adapter (such as
   `holiday_calendar.csv` and `promotion_calendar.csv`) instead of crashing.
3. Run `profile.py` and `seed_real.py` on the 2-store CSV sample and confirm both succeed.
4. Run `profile.py` on the full parquet file and update `docs/DATA_CONTRACT.md`.

## Glossary

- **Schema_Map**: The YAML configuration at `server/config/schema_map.yaml` that maps canonical
  field names (e.g. `on_hand`) to the list of accepted source column names (aliases).
- **Canonical_Field**: A fixed field name used throughout the pipeline (`date`, `store_id`,
  `sku_id`, `units_sold`, `on_hand`, `on_promo`, `unit_price`, `unit_margin`, `unit_cost`).
- **Alias**: An alternative source column name that resolves to a canonical field via the
  Schema_Map (e.g. `on_hand_eod` resolves to `on_hand`).
- **Seed_Real**: The CLI script `server/cli/seed_real.py` invoked via `make seed-real`. It
  iterates every tabular file in `data/raw/` and calls `ingest_file()` on each.
- **Ingest_Pipeline**: The end-to-end routine in `server/app/services/ingest/pipeline.py` that
  validates, archives, quarantines bad rows, and writes canonical Parquet output.
- **CanonicalTabularAdapter**: The only registered ingest adapter. It accepts a file only if
  `date`, `store_id`, and `sku_id` can all be resolved via the Schema_Map.
- **UploadSafetyError**: The exception raised by `registry.resolve()` when no adapter accepts the
  file's column set. Defined in `server/app/services/ingest/safety.py`.
- **Non_Observation_File**: A raw file that lacks the `(date, store_id, sku_id)` triple (e.g.
  `holiday_calendar.csv`, `promotion_calendar.csv`, `dev_labels.csv`, `dev_truth.csv`,
  `sku_master.csv`, `store_master.csv`).
- **Profiler**: The read-only DuckDB script `server/cli/profile.py` invoked via `make profile`.
  It never modifies any file and writes `reports/data_profile.md`.
- **Quality_Gate**: The two numeric thresholds in Schema_Map — `max_quarantine_rate` (5%) and
  `max_missing_day_rate` (50%) — that must not be exceeded for an ingest run to complete.
- **Data_Contract**: The file `docs/DATA_CONTRACT.md` that documents verified column names,
  types, row counts, and date ranges for every raw file.

---

## Requirements

### Requirement 1: Schema_Map aliases cover all real column names

**User Story:** As a data engineer, I want `schema_map.yaml` to include every column name that
appears in the real data files, so that no canonical field resolves to `None` during ingest.

#### Acceptance Criteria

1. THE Schema_Map SHALL list `on_hand_eod` as an alias for the `on_hand` canonical field.
2. THE Schema_Map SHALL list `unit_price_inr` as an alias for the `unit_price` canonical field.
3. THE Schema_Map SHALL list `unit_margin_inr` as an alias for the `unit_margin` canonical field.
4. THE Schema_Map SHALL define a `unit_cost` canonical key with aliases `unit_cost` and
   `unit_cost_inr`.
5. WHEN the Ingest_Pipeline resolves columns from `daily_sales_inventory_sample_2stores.csv`,
   THE CanonicalTabularAdapter SHALL map `on_hand_eod` to the `on_hand` canonical field so that
   no observation row has `on_hand = None` due to an unrecognised column name.
6. WHEN the Ingest_Pipeline resolves columns from `sku_master.csv` via any future adapter,
   THE Schema_Map SHALL map `unit_price_inr` to `unit_price` and `unit_margin_inr` to
   `unit_margin`.
7. IF the Schema_Map YAML file is loaded and `column_aliases` is queried for `unit_cost`,
   THEN THE Schema_Map SHALL return the tuple `('unit_cost', 'unit_cost_inr')`.

### Requirement 2: Seed_Real completes without crashing on Non_Observation_Files

**User Story:** As a data engineer, I want `seed_real.py` to report skipped files gracefully, so
that files without the `(date, store_id, sku_id)` triple do not abort the entire ingestion run.

#### Acceptance Criteria

1. WHEN Seed_Real encounters a file for which no ingest adapter is registered, THE Seed_Real
   SHALL print a "skipped" message identifying the filename and reason, and SHALL continue to
   the next file without raising an unhandled exception.
2. WHEN Seed_Real processes `data/raw/` with the 2-store sample files present, THE Seed_Real
   SHALL complete with exit code 0 even though `holiday_calendar.csv`, `promotion_calendar.csv`,
   `dev_labels.csv`, `dev_truth.csv`, `sku_master.csv`, and `store_master.csv` are present.
3. WHEN a file is skipped due to no matching adapter, THE Seed_Real SHALL output a line in the
   format `<filename>: skipped - <reason>` to standard output.
4. IF the registry raises `UploadSafetyError` for a file, THEN THE Seed_Real SHALL catch that
   exception, log the skip, and continue processing remaining files.
5. WHEN Seed_Real finishes iterating all files in `data/raw/`, THE Seed_Real SHALL print a
   summary line reporting the count of files ingested, skipped, and failed.

### Requirement 3: Profiler runs clean on all files in `data/raw/`

**User Story:** As a data engineer, I want `profile.py` to successfully profile all seven CSV
files in `data/raw/` and write `reports/data_profile.md`, so that I can verify the actual column
names and row counts before ingestion.

#### Acceptance Criteria

1. WHEN the Profiler is invoked with `data/raw/` containing the seven official CSV files,
   THE Profiler SHALL write `reports/data_profile.md` with status `VERIFIED`.
2. THE Profiler SHALL report all seven CSV files in the profile output with their row counts and
   SHA-256 fingerprints.
3. WHEN profiling `daily_sales_inventory_sample_2stores.csv`, THE Profiler SHALL detect
   `on_hand_eod` as the stock column and include its distribution statistics in the report.
4. THE Profiler SHALL complete without modifying any file in `data/raw/`.
5. WHILE the Profiler is running, THE Profiler SHALL NOT raise any unhandled exception for any
   of the seven files regardless of their column structure.

### Requirement 4: Ingest of 2-store CSV sample passes Quality_Gate

**User Story:** As a data engineer, I want `seed_real.py` to successfully ingest
`daily_sales_inventory_sample_2stores.csv` with all canonical fields populated, so that I can
confirm the alias fix works before running against the full 7.9 million-row parquet file.

#### Acceptance Criteria

1. WHEN Seed_Real ingests `daily_sales_inventory_sample_2stores.csv` with the corrected
   Schema_Map, THE Ingest_Pipeline SHALL produce a canonical Parquet file in `data/parquet/`
   with zero rows where `on_hand` is `None` due to an unresolved alias.
2. WHEN Seed_Real ingests `daily_sales_inventory_sample_2stores.csv`, THE Ingest_Pipeline
   SHALL report a `quarantine_rate` ≤ 5% in the generated ingest report.
3. WHEN Seed_Real ingests `daily_sales_inventory_sample_2stores.csv`, THE Ingest_Pipeline
   SHALL report a `missing_day_rate` ≤ 50% in the generated ingest report.
4. WHEN the ingest run completes, THE Ingest_Pipeline SHALL write an ingest quality report to
   `reports/ingest_<run_id>.md` listing row counts, quarantine rate, and missing-day rate.
5. WHEN Seed_Real is run a second time on the same file, THE Ingest_Pipeline SHALL return
   status `skipped_idempotent` and SHALL NOT create a duplicate Parquet output file.
6. IF a row in `daily_sales_inventory_sample_2stores.csv` has `on_hand_eod` equal to a valid
   non-negative integer, THEN THE Ingest_Pipeline SHALL store that value in the `on_hand` field
   of the canonical Parquet output.

### Requirement 5: Profiler correctly profiles `data/parquet/daily_sales_inventory.parquet`

**User Story:** As a data engineer, I want `profile.py` to include the full parquet file in its
report, so that I can verify the 7.9 million-row schema before updating the Data_Contract.

#### Acceptance Criteria

1. WHEN the Profiler is invoked on a directory that also contains
   `daily_sales_inventory.parquet`, THE Profiler SHALL profile the parquet file and include its
   row count, column types, date range, store count, and SKU count in `reports/data_profile.md`.
2. WHEN profiling `daily_sales_inventory.parquet`, THE Profiler SHALL report exactly 7,970,112
   rows in the output table.
3. WHEN profiling `daily_sales_inventory.parquet`, THE Profiler SHALL identify `on_hand_eod`
   as the stock column and report its distribution statistics.
4. THE Profiler SHALL complete the parquet profile without raising an unhandled exception and
   without modifying `data/parquet/daily_sales_inventory.parquet`.

### Requirement 6: Data_Contract is updated to VERIFIED status

**User Story:** As a data engineer, I want `docs/DATA_CONTRACT.md` to reflect the actual
discovered column names, types, and row counts, so that downstream developers have an accurate
reference for all eight data files.

#### Acceptance Criteria

1. WHEN the Data_Contract is updated, THE Data_Contract SHALL change its status header from
   `PROVISIONAL` to `VERIFIED`.
2. THE Data_Contract SHALL list the actual source column names for every field in the
   `observations` table (§2.1), replacing all `UNKNOWN` entries with the confirmed values from
   `daily_sales_inventory_sample_2stores.csv` and `daily_sales_inventory.parquet`.
3. THE Data_Contract SHALL document the row count (7,970,112) and date range of
   `daily_sales_inventory.parquet`.
4. THE Data_Contract SHALL document the actual column names and types for
   `sku_master.csv`, `store_master.csv`, `holiday_calendar.csv`, `promotion_calendar.csv`,
   `dev_labels.csv`, and `dev_truth.csv`.
5. THE Data_Contract SHALL document which raw files cannot be ingested by the
   CanonicalTabularAdapter (holiday_calendar, promotion_calendar, dev_labels, dev_truth,
   sku_master, store_master) and state the reason (missing `(date, store_id, sku_id)` triple).
6. WHEN the Data_Contract is updated, THE Data_Contract SHALL preserve all existing rules in
   §3 (Mandatory Data & Ingest Rules) without modification.
