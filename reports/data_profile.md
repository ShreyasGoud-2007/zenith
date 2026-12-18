# Phantom Radar - Data Profile Report

> **Status:** `VERIFIED` - Profiled 7 tabular file(s) in `data/raw/` using DuckDB (read-only).

## 1. Files Found & SHA-256 Fingerprints

| File | Rows | Columns | SHA-256 |
|---|---:|---:|---|
| `daily_sales_inventory_sample_2stores.csv` | 110,400 | 6 | `4edc18f4ae0ddf803c645a6208de576775833f4c6324abb0a567aace03484626` |
| `dev_labels.csv` | 2,905 | 8 | `071e2b9d7e9a4b53df352250383ff98bf2a8ce6c582c85126b91d551a5544b2b` |
| `dev_truth.csv` | 24,639 | 5 | `8ee202a3faa60f6f0b8c9a59f643ec0a794f4e1b719591b5b19bf10d563abe87` |
| `holiday_calendar.csv` | 27 | 5 | `d089e04f8f5af0453e5cccf41b5ae342bdc34de92e1af25e9c54573fd1479423` |
| `promotion_calendar.csv` | 1,789 | 10 | `d7df21ec277d20cc24624cd1ddce2f8852005460dfed8701bcf4bddcb8f30b27` |
| `sku_master.csv` | 800 | 11 | `bd7f4361ccf9c8565d0e6c7d7c9d16b0f01cdf4deb6f47ed25bed3713b69af70` |
| `store_master.csv` | 25 | 10 | `0b31f061ea9723e3f1ec727011b5de08e7d0a0b7b5aeac99e12175b7c1207e98` |

## 2. Cross-File Feature Availability

- **Price column present:** Yes
- **Cost/margin column present:** Yes
- **Category column present:** Yes
- **Location/shelf column present:** Yes
- **Label-file shape:** label column `label_type` (3 distinct values, 2905 rows), label column `label_type` (3 distinct values, 24639 rows), label column `label_split` (2 distinct values, 25 rows)

## 3. Per-File Details

### `daily_sales_inventory_sample_2stores.csv`

- **Row count:** 110,400
- **Grain:** One row per (date, store_id, sku_id)
- **Date range:** 2026-06-03 to 2026-09-30
- **Stores:** 2
- **SKUs:** 597
- **Zero-sale rows:** 65,162 (present as explicit rows)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** min=0.00, p25=6.00, median=9.00, p75=17.00, max=520.00, mean=14.79
- **Share of rows with stock = 0:** 3.7853%
- **Promotion coverage:** 11.7165%
- **Store/attribute cardinalities:** None detected

| Column | DuckDB Type |
|---|---|
| `date` | `DATE` |
| `store_id` | `VARCHAR` |
| `sku_id` | `VARCHAR` |
| `units_sold` | `BIGINT` |
| `on_hand_eod` | `BIGINT` |
| `on_promo` | `BIGINT` |

### `dev_labels.csv`

- **Row count:** 2,905
- **Grain:** One row per (episode_start_date, store_id, sku_id)
- **Date range:** 2026-03-16 to 2026-09-02
- **Stores:** 13
- **SKUs:** 702
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** `UNKNOWN` (no promotion column detected)
- **Store/attribute cardinalities:** `episode_id` (2,905), `counts_as_positive` (2), `continues_after_window` (2)

| Column | DuckDB Type |
|---|---|
| `episode_id` | `VARCHAR` |
| `store_id` | `VARCHAR` |
| `sku_id` | `VARCHAR` |
| `label_type` | `VARCHAR` |
| `counts_as_positive` | `BOOLEAN` |
| `episode_start_date` | `DATE` |
| `last_date_in_window` | `DATE` |
| `continues_after_window` | `BOOLEAN` |

### `dev_truth.csv`

- **Row count:** 24,639
- **Grain:** One row per (date, store_id, sku_id)
- **Date range:** 2026-06-04 to 2026-09-02
- **Stores:** 13
- **SKUs:** 702
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** `UNKNOWN` (no promotion column detected)
- **Store/attribute cardinalities:** `episode_id` (2,905)

| Column | DuckDB Type |
|---|---|
| `date` | `DATE` |
| `store_id` | `VARCHAR` |
| `sku_id` | `VARCHAR` |
| `label_type` | `VARCHAR` |
| `episode_id` | `VARCHAR` |

### `holiday_calendar.csv`

- **Row count:** 27
- **Grain:** One row per (date)
- **Date range:** 2025-01-14 to 2026-12-25
- **Stores:** `UNKNOWN` (no store column detected)
- **SKUs:** `UNKNOWN` (no SKU column detected)
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** `UNKNOWN` (no promotion column detected)
- **Store/attribute cardinalities:** None detected

| Column | DuckDB Type |
|---|---|
| `date` | `DATE` |
| `holiday_name` | `VARCHAR` |
| `holiday_type` | `VARCHAR` |
| `scope` | `VARCHAR` |
| `date_certainty` | `VARCHAR` |

### `promotion_calendar.csv`

- **Row count:** 1,789
- **Grain:** One row per (start_date)
- **Date range:** 2025-03-24 to 2026-09-24
- **Stores:** `UNKNOWN` (no store column detected)
- **SKUs:** `UNKNOWN` (no SKU column detected)
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 1,608
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** 100.0000%
- **Store/attribute cardinalities:** None detected

| Column | DuckDB Type |
|---|---|
| `promo_id` | `VARCHAR` |
| `promo_name` | `VARCHAR` |
| `promo_type` | `VARCHAR` |
| `scope_level` | `VARCHAR` |
| `scope_value` | `VARCHAR` |
| `store_scope` | `VARCHAR` |
| `store_scope_value` | `VARCHAR` |
| `start_date` | `DATE` |
| `end_date` | `DATE` |
| `discount_pct` | `BIGINT` |

### `sku_master.csv`

- **Row count:** 800
- **Grain:** One row per (sku_id)
- **Date range:** `UNKNOWN` (no date column detected)
- **Stores:** `UNKNOWN` (no store column detected)
- **SKUs:** 800
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** `UNKNOWN` (no promotion column detected)
- **Store/attribute cardinalities:** None detected

| Column | DuckDB Type |
|---|---|
| `sku_id` | `VARCHAR` |
| `sku_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `sub_category` | `VARCHAR` |
| `brand` | `VARCHAR` |
| `pack_size` | `VARCHAR` |
| `unit_price_inr` | `DOUBLE` |
| `unit_cost_inr` | `DOUBLE` |
| `unit_margin_inr` | `DOUBLE` |
| `shelf_life_class` | `VARCHAR` |
| `case_pack` | `BIGINT` |

### `store_master.csv`

- **Row count:** 25
- **Grain:** One row per (opening_date, store_id)
- **Date range:** 2013-05-30 to 2023-09-28
- **Stores:** 25
- **SKUs:** `UNKNOWN` (no SKU column detected)
- **Zero-sale rows:** `UNKNOWN` (no sales column detected)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** `UNKNOWN` (no stock column detected)
- **Share of rows with stock = 0:** `UNKNOWN`
- **Promotion coverage:** `UNKNOWN` (no promotion column detected)
- **Store/attribute cardinalities:** `store_name` (25), `format` (3), `size_sqft` (22), `city` (20), `state` (13), `city_tier` (3), `region` (5)

| Column | DuckDB Type |
|---|---|
| `store_id` | `VARCHAR` |
| `store_name` | `VARCHAR` |
| `format` | `VARCHAR` |
| `size_sqft` | `BIGINT` |
| `city` | `VARCHAR` |
| `state` | `VARCHAR` |
| `city_tier` | `BIGINT` |
| `region` | `VARCHAR` |
| `opening_date` | `DATE` |
| `label_split` | `VARCHAR` |
