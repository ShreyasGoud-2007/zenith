# Plan — Prompt 4: Ingest and synthetic data

1. Inspect `docs/DATA_CONTRACT.md`, `base.py`, `sqlite.py`, `history.py`, `.gitignore`, and `Makefile` (`T0`).
2. Create `server/config/schema_map.yaml` defining column alias mappings, upload safety limits, and quality-gate thresholds (`T1`).
3. Implement `server/app/services/ingest/` (`models.py`, `safety.py`, `registry.py`, `pipeline.py`) with content sniffing, size/row/col caps, separate-process parse timeout, SHA-256 immutable `data/raw_store/` archival, streaming validation, quarantine, idempotency, quality gates with audited admin override, Parquet output, and `reports/ingest_<runid>.md` (`T1`–`T4`).
4. Implement `DuckDBHistoryReader` in `server/app/repositories/history.py` and add ingest run / quarantine / catalog write helpers in `base.py` and `sqlite.py`.
5. Implement `server/cli/seed_synthetic.py` (25 stores x 800 SKUs x 540 days + planted truth + 3x40x120 sample in `data/samples/`, all `source=synthetic`) and `server/cli/seed_real.py`, and wire `Makefile` targets (`T5`, `T6`).
6. Write `server/tests/integration/test_ingest.py` covering idempotency, corrupt/oversized/wrong-type/duplicate/formula-injection files, missing-row preservation, and quality-gate override (`T7`).
7. Run `seed-synthetic`, `test_ingest.py`, `ruff`, `lint-imports`, `check_ci.py`, `mypy`, and full `pytest` (`T8`).
