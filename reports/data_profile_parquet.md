# Phantom Radar - Data Profile Report

> **Status:** `VERIFIED` - Profiled 1 tabular file(s) in `data/raw/` using DuckDB (read-only).

## 1. Files Found & SHA-256 Fingerprints

| File | Rows | Columns | SHA-256 |
|---|---:|---:|---|
| `daily_sales_inventory.parquet` | 7,970,112 | 6 | `23f05dbbad1a74ad291ff80606a8ed28ccaf145ca252417fbf5cb3a992ce9825` |

## 2. Cross-File Feature Availability

- **Price column present:** No
- **Cost/margin column present:** No
- **Category column present:** No
- **Location/shelf column present:** No
- **Label-file shape:** None detected

## 3. Per-File Details

### `daily_sales_inventory.parquet`

- **Row count:** 7,970,112
- **Grain:** One row per (date, store_id, sku_id)
- **Date range:** 2025-04-01 00:00:00 to 2026-09-30 00:00:00
- **Stores:** 25
- **SKUs:** 800
- **Zero-sale rows:** 3,977,505 (present as explicit rows)
- **Duplicate key rows:** 0
- **Negative values:** 0 across numeric columns
- **Stock distribution:** min=0.00, p25=6.00, median=11.00, p75=20.00, max=1780.00, mean=17.74
- **Share of rows with stock = 0:** 2.2052%
- **Promotion coverage:** 12.9813%
- **Store/attribute cardinalities:** None detected

| Column | DuckDB Type |
|---|---|
| `date` | `TIMESTAMP_NS` |
| `store_id` | `VARCHAR` |
| `sku_id` | `VARCHAR` |
| `units_sold` | `SMALLINT` |
| `on_hand_eod` | `INTEGER` |
| `on_promo` | `TINYINT` |
