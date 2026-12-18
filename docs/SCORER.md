# Phantom Radar — Scorer Contract (`evaluate.py`)

> **Status:** `PROVISIONAL` — `data/raw/evaluate.py` and `docs/problem_statement.md` are not present yet. All unverified CLI flags, file formats, and exact scoring edge cases are marked `UNKNOWN`.

---

## 1. Known Scoring Specification (`README.md` §1, §3.3, §4.1, §4.3)

- **Primary metrics:** `precision@20` per store-day, plus `recall`, evaluated against hidden labels on ~3% of rows (`README.md` §1).
- **Daily budget invariant:** At most **20 SKUs per store per day** (`README.md` §3.3, `RULES.md` §31). Empty slots are permitted when candidates fall below the confidence threshold.
- **Required output fields (`README.md` §3.3):**
  - Store identifier
  - SKU identifier
  - Confidence / suspicion score
  - One-line reason (derived from measurable evidence only)
  - Stretch typology label: `phantom` / `misplaced` / `delisted` (`README.md` §1, §3.3)
- **Organisers' scorer rule (`README.md` §4.3):** Once obtained, `data/raw/evaluate.py` is executed **unmodified** and its output is what is reported.

---

## 2. Unverified Details (`UNKNOWN` Until `evaluate.py` Arrives)

| Item | Status | How to Resolve |
|---|---|---|
| Exact CLI command & arguments for `evaluate.py` | `UNKNOWN` | Place `evaluate.py` in `data/raw/`, inspect its `argparse` / `main`, and run once on a dummy submission. |
| Expected submission file format (CSV / Parquet / JSON) | `UNKNOWN` | Inspect `data/raw/evaluate.py` and `docs/problem_statement.md`. |
| Exact column names, ordering, and date format in submission | `UNKNOWN` | Inspect `data/raw/evaluate.py` and `docs/problem_statement.md`. |
| Score column meaning (rank vs float score vs probability) & tie-breaking | `UNKNOWN` | Inspect `data/raw/evaluate.py`. |
| Handling of store-days with `< 20` flagged items or `0` positive labels | `UNKNOWN` | Inspect `data/raw/evaluate.py`. |
| Stretch typology scoring (`phantom` / `misplaced` / `delisted`) | `UNKNOWN` | Inspect `data/raw/evaluate.py` and `docs/problem_statement.md`. |
| Hidden label file format & evaluation window | `UNKNOWN` | Inspect `data/raw/evaluate.py` (never peek at or train on hidden labels, `RULES.md` §64). |

---

## 3. Dummy Submission Smoke Test

- **Status:** Not run (`data/raw/evaluate.py` does not exist yet).
- **Next step:** Once `data/raw/evaluate.py` is added, run it unmodified on a trivial dummy submission, verify exit code `0`, record the exact CLI command and expected schema here, and update status to `VERIFIED`.
