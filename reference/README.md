# R1 — The Phantom Stock-Out Detector

**Saffron Retail Group** is a fictional Indian grocery and FMCG chain (FMCG = fast-moving consumer goods, the everyday packaged products). It runs 25 stores in three formats: large *Saffron Hyper* hypermarkets, mid-size *Saffron Market* supermarkets and small *Saffron Express* convenience stores. Every night, the store system reorders an item only when its **recorded** stock runs low. Suppose the system says 6 units of a razor pack are in stock. But those units were stolen, damaged, or are sitting in the wrong aisle. Then the item never gets reordered and never shows as out of stock online. The shelf is empty, sales quietly drop to zero, and nobody notices for weeks. This is one of retail's most expensive invisible leaks.

> **In short**
>
> - **You get:** daily sales and system stock for 25 stores, 2025-04-01 → 2026-09-30, plus public labels for the 13 dev stores.
> - **You build:** for every store and every test day (2026-09-03 to 2026-09-30), a ranked "go check this shelf" list of **at most 20** SKUs.
> - **You submit:** `submission/R1_predictions.csv` inside your team zip `teamID_R1.zip`, plus the code that makes it and a `README.md` (see **What to submit**).
> - **How you're scored:** precision@20 (higher is better). It is the share of your 20 daily picks that are really wrong shelves, averaged over 12 test stores × 28 test days.
> - **Main rule (no look-ahead):** the list for day *d* must use only data up to and including day *d − 1*.

**Your job:** from daily sales and system inventory, flag the SKU–store combinations where the recorded stock is almost certainly wrong. (A **SKU**, or stock-keeping unit, is one specific product.) Rank them so that each store manager can physically check **only the top 20 each morning**.

Desired output (from the problem statement):

1. A ranked daily "go check this shelf" list: store, SKU, confidence, and a one-line reason in plain English.
2. The `evaluate.py` score: precision@20 per store-day, plus recall on the hidden labels.
3. A simple screen or notebook view showing the sales-vs-stock chart for any flagged SKU, so the manager trusts the alert.
4. An estimate of the rupees recovered per year, with the arithmetic shown.

*Stretch:* tell a **phantom stock-out** apart from **misplaced on the wrong shelf** and from a **delisted item**, using their different signal shapes.

Words used in this README:

- **store-day**: one store on one date. A **store-SKU-day** is one SKU in one store on one date.
- **on-hand**: the stock the store system records as being in the store.
- **precision@20**: of the 20 SKUs you flag for a store-day, the share that are really wrong shelves.
- **recall**: of all the really wrong shelf-days, the share you flagged.
- **dev window / dev stores**: the period and stores whose labels (correct answers) are public, so you can check your method.
- **test window / test stores**: the period and stores you are scored on. Their labels are hidden.

---

## Synthetic data notice

All data in this package is **synthetic**. It was generated for the TalentAP Mega Hackathon 2026. Saffron Retail Group, its stores and every brand name are fictional. Any resemblance to a real company or brand is coincidental. City names are real (used only for realism). City tiers follow the Government of India HRA (House Rent Allowance) city classification. X = tier 1, Y = tier 2, other cities = tier 3. Prices are realistic 2025 Indian retail prices in rupees, but they are not quotes for any real product. The data contains no real personal data.

---

## What's in the box

| File | Rows | What it is |
|---|---:|---|
| `data/daily_sales_inventory.parquet` | 7,970,112 | **Main table.** One row per store × SKU × day, 2025-04-01 → 2026-09-30 (548 days, 14,544 store-SKU combinations). Units sold, system on-hand at end of day, promo flag. |
| `data/daily_sales_inventory_sample_2stores.csv` | 110,400 | The same columns for 2 stores × the last 120 days, for a quick look in Excel. |
| `data/store_master.csv` | 25 | Store format, size, city, state, city tier, region, and which label group the store is in. |
| `data/sku_master.csv` | 800 | Product catalogue: category, fictional brand, pack size, price, cost, margin, shelf-life class, case pack. These 800 packaged-goods SKUs are the slice of each store's range tracked for this project (no loose fresh produce, milk or bread). So store totals are not whole-store turnover. |
| `data/promotion_calendar.csv` | 1,789 | Every promotion: what it covers, which stores, dates, discount. |
| `data/holiday_calendar.csv` | 27 | Indian festivals and national holidays, 2025–2026. Some festivals are regional. |
| `data/dev_labels.csv` | 2,905 | **Public labels**, one row per episode (a run of days with the same problem on one shelf; see *Labels* below), for the 13 `dev_labelled` stores, 2026-06-04 → 2026-09-02. |
| `data/dev_truth.csv` | 24,639 | The same labels, one row per labelled store-SKU-day, in the exact format `evaluate.py` reads. |
| `sample_submission.csv` | 14,000 | A **valid** (but deliberately naive: random picks) submission for the test window. It shows the format only. |
| `evaluate.py` | – | The official scorer. The organisers run this exact file with the hidden test labels. |
| `baseline/baseline.py` | – | A simple, honest baseline that writes valid dev and test submissions. |

The main table is a **Parquet** file (a compressed table file that pandas reads). It needs `pandas` and `pyarrow` (`pip install pandas pyarrow`). Loading it takes about a second and under 1 GB of RAM. Once loaded, it uses about 0.15 GB, because the ids load as pandas categoricals (a memory-saving column type).

```python
import pandas as pd
df = pd.read_parquet("data/daily_sales_inventory.parquet")
```

---

## Data dictionary

### `daily_sales_inventory.parquet` (and the 2-store CSV sample)

| Column | Type | Description | Example | Can be missing? |
|---|---|---|---|---|
| `date` | date | Business day | 2026-07-14 | no |
| `store_id` | string | Store identifier (joins to `store_master`) | STR-BFPW | no |
| `sku_id` | string | Product identifier (joins to `sku_master`) | SKU-CT6HJD | no |
| `units_sold` | int | Units sold that day (point-of-sale, i.e. the billing counter) | 3 | no |
| `on_hand_eod` | int | **System-recorded** on-hand stock at the end of the day (EOD). It is counted after that day's sales, deliveries and any stock adjustments. This is what the store system *believes*. It can be wrong, and that is the whole point. | 12 | yes (rare) |
| `on_promo` | 0/1 | 1 if a promotion from `promotion_calendar.csv` covered this SKU in this store on this date | 0 | no |

The table is a full panel: every SKU a store carries appears on every day. This includes days when it sold nothing and days when the store was shut. Rows are sorted by `date`, `store_id`, `sku_id`.

### `store_master.csv`

| Column | Type | Description | Example |
|---|---|---|---|
| `store_id` | string | Store identifier | STR-BFPW |
| `store_name` | string | Store name | Saffron Market Gomti Nagar |
| `format` | string | `Hyper` (large hypermarket), `Market` (supermarket), `Express` (small convenience store) | Market |
| `size_sqft` | int | Selling area in square feet | 14900 |
| `city`, `state` | string | Location | Lucknow, Uttar Pradesh |
| `city_tier` | int | 1 / 2 / 3 (HRA X / Y / other) | 2 |
| `region` | string | North / South / East / West / Central | North |
| `opening_date` | date | When the store opened | 2015-08-24 |
| `label_split` | string | `dev_labelled`: public labels in `dev_labels.csv`. `test_hidden`: scored on the hidden test labels. | dev_labelled |

No column is missing.

### `sku_master.csv`

| Column | Type | Description | Example |
|---|---|---|---|
| `sku_id` | string | Product identifier | SKU-CT6HJD |
| `sku_name` | string | Brand + product + pack | Likhna Wax Crayons 24 shades |
| `category`, `sub_category` | string | Product hierarchy | General Merchandise / Stationery |
| `brand` | string | Fictional brand (`Saffron Select` is the chain's own label) | Likhna |
| `pack_size` | string | Pack size as printed | 24 shades |
| `unit_price_inr` | float | Selling price per unit, ₹ | 90.0 |
| `unit_cost_inr` | float | Cost per unit to the store, ₹ | 66.75 |
| `unit_margin_inr` | float | `unit_price_inr - unit_cost_inr`, ₹ | 23.25 |
| `shelf_life_class` | string | `long`, `short`, `chilled`, `frozen` | long |
| `case_pack` | int | Units per supplier case; replenishment arrives in whole cases | 4 |

No column is missing.

### `promotion_calendar.csv`

| Column | Type | Description | Example |
|---|---|---|---|
| `promo_id` | string | Promotion identifier | PRM-3KZLNH |
| `promo_name` | string | Name of the campaign | Fortnight Deal |
| `promo_type` | string | `price_off`, `bogo` (buy 1 get 1), `multibuy_buy2get1`, `festive_offer` | price_off |
| `scope_level` | string | What the promo covers: `sku`, `sub_category` or `category` | sku |
| `scope_value` | string | The SKU id(s) / sub-category / category names, separated by `\|` | SKU-K3KVMV |
| `store_scope` | string | `all` stores, or by `format`, `region` or `state` | format |
| `store_scope_value` | string | Formats / regions / states, separated by `\|` (empty when `all`) | Hyper\|Market |
| `start_date`, `end_date` | date | Inclusive dates | 2025-03-24 |
| `discount_pct` | int | Effective discount in % (`bogo` = 50, buy-2-get-1 = 33) | 50 |

`on_promo` in the main table is already derived from this file. You do not need to do the join yourself.

### `holiday_calendar.csv`

Columns:

- `date`
- `holiday_name`
- `holiday_type`: festival / national_holiday
- `scope`: national, south, north_west, west_south. This is where the festival is mainly celebrated.
- `date_certainty`: how the date is fixed, e.g. `fixed`, `lunar`, `moon_sighting`. For some festivals the day can be observed a day earlier or later.

Festival dates follow the lunar calendar. They were checked against published 2025/2026 holiday lists.

### `dev_labels.csv` (one row per labelled episode)

| Column | Type | Description |
|---|---|---|
| `episode_id` | string | Episode identifier |
| `store_id`, `sku_id` | string | Which shelf |
| `label_type` | string | `phantom`, `misplaced` or `delisted` (see *Labels* below) |
| `counts_as_positive` | bool | True for `phantom` and `misplaced` |
| `episode_start_date` | date | First day of the episode. It may be **before** the dev window. Those earlier days are labelled too, but only in this file (`dev_truth.csv` covers the dev window only). |
| `last_date_in_window` | date | Last labelled day, cut at 2026-09-02 |
| `continues_after_window` | bool | The episode was still going on 2026-09-02 |

### `dev_truth.csv` (one row per labelled store-SKU-day; same schema as the hidden test truth)

Columns: `date`, `store_id`, `sku_id`, `label_type`, `episode_id`.

Any (date, store, SKU) **not** listed is a negative (not a problem shelf).

---

## Labels: what counts as a "real phantom stock-out"

A store-SKU-day is **positive** when all three of these are true:

1. the item is still meant to be sold in that store;
2. its **shelf is actually empty**;
3. the **system still shows stock (`on_hand_eod` > 0)**.

There are two positive types:

* `phantom`: the units are physically gone (lost, stolen, damaged, or never actually received), but the system still counts them.
* `misplaced`: the units are somewhere in the store, but not on the shelf where customers can find them.

The third type is a **decoy** (a look-alike that is *not* a hit). It does *not* count as a positive:

* `delisted`: the chain discontinued the item. The shelf is empty on purpose. The system shows left-over stock until it is written off. The system is not "wrong" about anything a manager needs to fix. So a `delisted` flag uses up one of your 20 checks for nothing.

An **episode** is a run of consecutive days with the same label type for one store-SKU. About 3% of all store-SKU-days are positive: roughly 19 per store per day on average, varying by store and day.

**Labels do not react to your earlier lists.** A shelf that is wrong stays wrong until the data shows otherwise. Flagging it again on a later day counts as a hit again. (The metric stays exactly as described below.) In real life, a manager would check a shelf once and fix it. So in your write-up, explain how your list behaves from day to day. For example: do the same SKUs repeat, or do you rotate new candidates in? Judges look at this under *Real-world usability*.

---

## Know your data (honest warnings)

* **Zero sales are normal for many items.** Some SKUs sell several units a day, many sell a few a week, and some sell once a month. A run of zero-sales days is only suspicious relative to what that item normally does.
* **Demand moves.** Weekends, the start of the month, promotions, regional festivals and seasons all shift sales (summer drinks, monsoon snacks, winter skin care, Diwali gifting, and so on). Some items are often bought several at a time, so their daily sales are lumpy.
* **On-hand is the system's belief, not the truth.** It goes down with sales and up with deliveries. Sometimes it jumps or drops because of stock adjustments. The data does not label which change is which. Like most chains, Saffron typically does its stock counts at the start of each month. A count fixes the system figure to what was physically found.
* **The data is messy on purpose.** A few `on_hand_eod` values are missing or clearly mis-recorded for a day. On a handful of store-days, the on-hand feed failed for the whole store. Those store-days are still scored, so do not drop them. (Carrying the last known value forward is a reasonable fix.) Occasionally a whole store sells nothing for a day or more because it was shut. Some items get discontinued.
* **Stores differ.** Format, size and location change both demand and how often stock goes "missing".
* **The test window is in the main table.** Its sales and on-hand inputs are published so that you can produce lists for those days. You must still follow the no-look-ahead rule in *What to submit*. Check your method on the dev window the same way, or your dev score will be over-optimistic.

---

## Train / dev / test split

| Period | Stores | Labels |
|---|---|---|
| 2025-04-01 → 2026-06-03 | all 25 | none (history: use it to learn normal behaviour) |
| **Dev window** 2026-06-04 → 2026-09-02 (13 weeks) | 13 stores with `label_split = dev_labelled` | **public**: `data/dev_labels.csv`, `data/dev_truth.csv` |
| **Test window** 2026-09-03 → 2026-09-30 (28 days) | 12 stores with `label_split = test_hidden` | **hidden**: used by the organisers' `evaluate.py` run |

The test stores are listed in `store_master.csv`: STR-0UF9 (Saffron Market MVP Colony), STR-0XRP (Saffron Express Indiranagar), STR-1DFN (Saffron Market Palakkad), STR-32ZZ (Saffron Hyper Kharadi), STR-5J19 (Saffron Hyper Gachibowli), STR-7TC6 (Saffron Hyper Salt Lake), STR-A0J9 (Saffron Hyper Bopal), STR-GT91 (Saffron Market Dharampeth), STR-II7N (Saffron Express Lajpat Nagar), STR-RIU0 (Saffron Market Satara), STR-S0GJ (Saffron Express Madhapur), STR-YMG4 (Saffron Market RS Puram).

The split is by store. So the leaderboard (the score on the test stores) measures whether your method works on stores whose labels it has never seen. This is just like rolling it out to a new store. Stores in the two groups have similar formats.

---

## What to submit

Your team zip must look like this:

```
teamID_R1.zip                  a zip of your project (a fresh git clone)
├── README.md                  how to set up and run your code
├── submission/
│   └── R1_predictions.csv
└── FULL_CODE/                 This folder should contain all of your code:
                               your demo app + the code that created the
                               submission/ files
                               (see rules 7 and 8)
```

**Your code is required too.** Every team submits one zip of its whole project, as the *Participant Coding Guidelines* explain (zip a fresh `git clone` of your project). The zip holds **all** your code, not only the code that makes your submission files: also the code of the solution you demo (for example a web or mobile app, dashboard, API, command-line tool or notebook). It also holds your own `README.md` that explains how to set up and run everything. It is fine if everything sits inside one project folder in the zip.

- Write your **own** `README.md`. The *Participant Coding Guidelines* (rule 12) list what it must cover. If you built inside this pack's folder, replace this pack's README with yours (rename this one to `PACK_README.md` if you want to keep it).
- Put **all** your code inside a folder named exactly `FULL_CODE/`, at the top of your project: your demo app + the code that created the `submission/` files. At the top of your project, keep only `README.md`, `submission/`, `FULL_CODE/` and your `.gitignore` (plus a `LICENSE` file if you have one).
- Put `submission/` at the top of your project, next to your `README.md`.
- Commit the files in `submission/` to git. Make sure your `.gitignore` does not exclude them (for example with `*.csv` or `*.jsonl`).
- Before you commit, list `data/`, `models/`, `.env`, `.venv/` and `node_modules/` in your `.gitignore`. This keeps the pack's data files and downloaded models out of your zip. Your README should say where to put the data and how to get any models.

**Required:**

- `submission/R1_predictions.csv` (the predictions for the test window).
- The code that reproduces it, with a one-line command in your README.

**Optional:** the `predicted_type` column (stretch goal).

`R1_predictions.csv` is a CSV with a header and these columns:

| Column | Required | Rule |
|---|---|---|
| `date` | yes | `YYYY-MM-DD`, every date from 2026-09-03 to 2026-09-30 |
| `store_id` | yes | Submit lists for **all 25 stores**; the 12 `test_hidden` stores are scored |
| `sku_id` | yes | SKU to check |
| `rank` | yes | Whole number 1–20, unique within each (date, store) list |
| `confidence` | yes | Number between 0 and 1 |
| `reason` | yes | One-line plain-English reason (judges read these) |
| `predicted_type` | optional | Stretch goal: `phantom`, `misplaced` or `delisted` (blank allowed) |

Example row:

```
date,store_id,sku_id,rank,confidence,reason,predicted_type
2026-09-03,STR-BFPW,SKU-CT6HJD,1,0.93,"No sales for 9 days while system shows 7 units; usually sells about 2.4 per day",phantom
```

### Checklist

Rules 1–5 are format rules. Rules 6–8 are the **no-look-ahead and reproducibility rules**. ("Look-ahead" means using data you would not yet have had on that day.)

1. The file is `submission/R1_predictions.csv`, with a header row and the columns above.
2. It has lists for every date from 2026-09-03 to 2026-09-30, for all 25 stores. (A scored store-day with no rows scores 0, and `evaluate.py` warns you about it.)
3. **At most 20 rows per (date, store).**
4. No duplicate (date, store, SKU).
5. `rank` is unique within each (date, store) list.
6. The list for day *d* must use **only data up to and including day *d − 1***. That is what the store knows before opening on day *d*. Using day *d* itself or any later day is not allowed (for example, "did sales come back next week?").
7. Your team zip must include the **code that reproduces your submission** from the files in `data/`, with a one-line command in your README.
8. That code must also run on a copy of the main table that **ends earlier than 2026-09-30**. It must then produce lists for the dates it can.

If rule 3, 4 or 5 is broken, `evaluate.py` stops with an error message that tells you what to fix.

How rules 6–8 are checked: the organisers analyse your submitted lists and your code for signs of look-ahead. They may also ask you to run your code on your own laptop, in front of the jury, on an "as-of" copy. (An as-of copy is the main table cut off at an earlier date. The organisers choose the cut-off test dates.) They then compare the new lists with your submitted ones. A mismatch that points to look-ahead is treated as leakage under *Technical soundness*, and the hidden-split score (your score on the test stores) can be voided.

---

## How you're scored

`evaluate.py` is the same file for you and for the organisers.

**Primary score = mean precision@20 per store-day.**

- For each scored (date, store): `hits / 20`.
- A hit is a submitted row whose (date, store, SKU) is labelled `phantom` or `misplaced`.
- A list with fewer than 20 rows is **still divided by 20**.
- A store-day with no rows scores 0 and is reported.
- The primary score is the average over all scored store-days (test: 28 dates × 12 stores = 336).
- Range 0–1, higher is better.

In plain words: for each store and day, count your flags that are real `phantom` or `misplaced` shelves. Divide by 20, then average. A score of 0.5 means that, on average, 10 of a manager's 20 checks find a real problem. Empty places in a short list count as misses. The baseline scores about **0.40** on dev.

**Also reported:**

- **row recall**: hits ÷ all positive store-SKU-days (the share of all wrong-shelf days you caught);
- **episode recall**: the share of positive episodes you flagged on at least one of their days;
- the share of your flags spent on `delisted` decoys;
- **type accuracy** for the stretch goal, if you add `predicted_type`.

**Ceiling:** on some store-days, fewer than 20 shelves are actually wrong. So even a perfect list cannot reach 1.0. `evaluate.py` prints that ceiling so you know how far you can go.

**Constants** (top of `evaluate.py`): `K = 20`, `MAX_PER_STORE_DAY = 20`, `POSITIVE_TYPES = (phantom, misplaced)`, `DECOY_TYPES = (delisted,)`.

Rows for dates or stores that are not in the truth file are ignored. So you can submit for everything.

This leaderboard number is **20% of the judging**. The full rubric:

| What judges look at | Share |
|---|---|
| Problem framing & assumptions | 20% |
| Technical soundness | 25% |
| **Score on hidden split** | **20%** |
| Real-world usability | 15% |
| Responsibility | 15% |
| Demo & communication | 5% |

A simple, correct, well-explained method beats a complex, shaky one.

---

## Hour Zero quick start

Run these from this folder (the folder that has this README). You need Python ≥ 3.9 with `pandas`, `numpy`, `pyarrow` installed (`pip install pandas numpy pyarrow`).

On Mac/Linux, type `python3` instead of `python`.

Copy and run these three commands one at a time:

```bash
python baseline/baseline.py
python evaluate.py --submission submission/R1_predictions_dev.csv --truth data/dev_truth.csv
python -m json.tool score.json
```

What each command does:

1. **Runs the baseline.** It writes two files:
    - `submission/R1_predictions.csv`: the **test submission** (test window). This is the file you submit. Your own solution must write a file with this name and format.
    - `submission/R1_predictions_dev.csv`: the dev predictions, for checking your score.
2. **Scores the dev predictions** against the public dev labels. The report is printed on screen and saved in `score.json`. Look for the line that starts with `PRIMARY`.
3. **Shows the result** in `score.json` in a readable way.

The baseline flags SKUs with **N = 7+ zero-sales days (up to the previous day) while the system shows stock**. It ranks them by "usual daily sales × days without a sale". It follows the no-look-ahead rule. It also runs on shorter as-of copies of the data. It scores about **0.40** precision@20 on dev. Beat it!

Ideas: model what "normal" looks like for each item; think about which zero-sales runs are surprising; look at what the past on-hand history tells you; compare stores; read the stretch goal again. For the rupee estimate, `sku_master.csv` has price and margin for every SKU.

---

## Assumptions you may make (from the problem statement)

* Sales of exactly zero for N consecutive days while stock is positive is suspicious. You choose N and justify it.
* Demand is roughly stable week-over-week unless a promotion or holiday is flagged.
* Slow-moving SKUs legitimately have zero-sales days; your model must not drown in these false positives.
* No store-level camera, RFID, or staff data exists.
* A manager can verify at most 20 SKUs per store per day; your model must respect this budget.

---

## Licence

Synthetic data generated.
