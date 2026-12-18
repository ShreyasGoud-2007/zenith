# Phantom Radar — Data Contract

> **Status:** `VERIFIED` — All official RT-01 files have been placed in `data/raw/` and profiled with `make profile`. Column names, types, row counts, and ingest behavior have been confirmed.

---

## 1. Provided Files & Usage (`data/raw/`)

| File | Present? | Rows | How Used |
|---|---|---:|---|
| `daily_sales_inventory_sample_2stores.csv` | Yes | 110,400 | 2-store development sample; ingested as observations via `make seed-real` |
| `sku_master.csv` | Yes | 800 | SKU catalog; not ingested as observations (no `date` column) |
| `store_master.csv` | Yes | 25 | Store catalog; not ingested as observations (no `date`/`sku_id`) |
| `holiday_calendar.csv` | Yes | 27 | Holiday reference; not ingested as observations (no `store_id`/`sku_id`) |
| `promotion_calendar.csv` | Yes | 1,789 | Promotion events; not ingested as observations (no `date`/`store_id`/`sku_id` triple) |
| `dev_labels.csv` | Yes | 2,905 | Episode-level evaluation labels; not ingested as observations (no `date` column) |
| `dev_truth.csv` | Yes | 24,639 | Daily-level ground truth; has the triple but fails quality gate (86% missing-day rate) |

**Full canonical dataset:** `data/parquet/daily_sales_inventory.parquet` — 7,970,112 rows, 25 stores, 800 SKUs, 2025-04-01 to 2026-09-30.

---

## 2. Canonical Tables (Verified)

### 2.1 Daily Store–SKU Observations (`observations` — Parquet, `data/parquet/`)

Grain: one row per `(date, store_id, sku_id)` **only when a record exists**.
Full dataset: 7,970,112 rows × 25 stores × 800 SKUs, 2025-04-01 to 2026-09-30.
2-store sample: 110,400 rows × 2 stores × 597 SKUs, 2026-06-03 to 2026-09-30.

| Canonical Column | Meaning | Type | Unit | Nullable | Source Column |
|---|---|---|---|---|---|
| `date` | Trading / calendar date | `DATE` | ISO date | No | `date` |
| `store_id` | Store identifier | `VARCHAR` | Identifier | No | `store_id` |
| `sku_id` | Product SKU identifier | `VARCHAR` | Identifier | No | `sku_id` |
| `units_sold` | Units sold on `date` | `INTEGER` | Units | Yes | `units_sold` |
| `on_hand` | System inventory on hand EOD | `FLOAT` | Units | Yes | `on_hand_eod` |
| `on_promo` | SKU was on promotion | `BOOLEAN` | Flag | No | `on_promo` |

**Note:** The source column is `on_hand_eod`; it maps to the canonical `on_hand` field via the alias `on_hand_eod` in `server/config/schema_map.yaml`.

Stock distribution (full parquet): min=0, p25=6, median=11, p75=20, max=1780, mean=17.74.
Zero-stock share: 2.2%. Promotion coverage: 13.0%.

### 2.2 Store Metadata (`store_master.csv`)

25 stores, 3 formats (Hyper, Market, Express), 5 regions, 13 states.

| Column | Type | Description |
|---|---|---|
| `store_id` | VARCHAR | Store identifier (canonical: `store_id`) |
| `store_name` | VARCHAR | Full store name |
| `format` | VARCHAR | Store format (canonical: `store_format`) — Hyper / Market / Express |
| `size_sqft` | BIGINT | Floor area in square feet |
| `city` | VARCHAR | City (20 distinct) |
| `state` | VARCHAR | Indian state (13 distinct) |
| `city_tier` | BIGINT | City tier 1/2/3 |
| `region` | VARCHAR | Region (5 distinct: North/South/East/West/Central) |
| `opening_date` | DATE | Store opening date (2013-05-30 to 2023-09-28) |
| `label_split` | VARCHAR | Evaluation split: `dev_labelled` or `test_hidden` |

**Note:** `format` resolves to canonical `store_format` via alias. This file is NOT ingested as observations (no `date`/`sku_id`).

### 2.3 SKU / Financial Attributes (`sku_master.csv`)

800 SKUs with pricing, margin, and product taxonomy.

| Column | Canonical Field | Type | Description |
|---|---|---|---|
| `sku_id` | `sku_id` | VARCHAR | SKU identifier |
| `sku_name` | `sku_name` | VARCHAR | Full product name |
| `category` | `category` | VARCHAR | Top-level product category |
| `sub_category` | — | VARCHAR | Sub-category (not mapped to canonical; enrichment only) |
| `brand` | — | VARCHAR | Brand name |
| `pack_size` | — | VARCHAR | Pack size description (e.g. "200 g") |
| `unit_price_inr` | `unit_price` | DOUBLE | Selling price (INR ₹) |
| `unit_cost_inr` | `unit_cost` | DOUBLE | Cost per unit (INR ₹) |
| `unit_margin_inr` | `unit_margin` | DOUBLE | Margin per unit (INR ₹) |
| `shelf_life_class` | — | VARCHAR | Shelf-life class: `long` / `short` / `perishable` |
| `case_pack` | — | BIGINT | Units per case pack |

All three INR columns resolve to their canonical fields via aliases in `server/config/schema_map.yaml`. This file is NOT ingested as observations (no `date` column).

### 2.4 Reference / Label Files (not ingested as observations)

| File | Columns | Reason not ingested |
|---|---|---|
| `holiday_calendar.csv` | date, holiday_name, holiday_type, scope, date_certainty | No `store_id` or `sku_id` |
| `promotion_calendar.csv` | promo_id, promo_name, promo_type, scope_level, scope_value, store_scope, store_scope_value, start_date, end_date, discount_pct | No `date`/`store_id`/`sku_id` triple |
| `dev_labels.csv` | episode_id, store_id, sku_id, label_type, counts_as_positive, episode_start_date, last_date_in_window, continues_after_window | No `date` column (episode-level, not daily) |
| `dev_truth.csv` | date, store_id, sku_id, label_type, episode_id | Has triple but 86% missing-day rate exceeds quality gate (50% limit) |

`dev_truth.csv` and `dev_labels.csv` are evaluation ground truth. Never used for training or feature engineering (`RULES.md` §64).

---

## 3. Mandatory Data & Ingest Rules

(Preserved from original — all rules remain binding)

1. **No record is NOT zero (`README.md` §4.1 #6, `RULES.md` §30):**
   - A missing `(date, store_id, sku_id)` row represents *no record* (store closed, feed gap, or SKU not stocked/listed yet), never `units_sold = 0`.
   - Deleting a row must never increase a SKU's phantom suspicion score.
2. **Stock-out immunity (`README.md` §4.1 #7, `RULES.md` §30):**
   - Any day with `on_hand <= 0` is a genuine/recorded stock-out and must never count as phantom stock evidence.
3. **Negative sales (`README.md` §4.2):**
   - Negative sales values represent customer returns or POS corrections; they are treated as *non-evidence* for phantom detection and are never silently coerced to zero.
4. **Closed days & holidays (`README.md` §1, §4.2):**
   - Store closed days or missing trading days do not count as silent days of zero demand.
5. **Duplicates, future dates, and impossible values (`README.md` §4 L1):**
   - Duplicate `(date, store_id, sku_id)` keys, unknown `store_id` / `sku_id` references, future dates, and impossible stock values are quarantined into `quarantine_rows` with an explicit reason and reported in `reports/ingest_<runid>.md`, never silently fixed or dropped.
6. **Raw data immutability (`RULES.md` §60):**
   - Files in `data/raw/` are never modified or committed to Git. Canonical history lives in `data/parquet/` and is queried via DuckDB.
