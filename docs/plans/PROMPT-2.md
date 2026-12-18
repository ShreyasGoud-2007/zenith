# Plan — Prompt 2: Data intake and contract

1. Confirm `data/raw/` is empty (except `.gitkeep`) and `docs/problem_statement.md` is absent; operate in `PROVISIONAL` mode (`T0`, `T1`).
2. Verify DuckDB `read_csv_auto` / `read_parquet` behaviour via `uv run python`.
3. Implement `server/cli/profile.py` to scan `data/raw/`, compute SHA-256 hashes, profile CSV/Parquet files with DuckDB without modifying `data/raw/`, and write `reports/data_profile.md` (`T2`).
4. Add `cli` to `server/pyproject.toml` (`ruff`/`mypy`) and replace the `profile` stub in `Makefile` with `cd server && uv run python -m cli.profile` (`T3`).
5. Write `docs/DATA_CONTRACT.md` (`PROVISIONAL`) and `docs/SCORER.md` (`PROVISIONAL`), marking every unverified filename, column, rule, and scorer detail `UNKNOWN` with resolution steps (`T4`, `T5`).
6. Add `server/tests/unit/test_profile.py` testing `profile.py` against a tiny CSV fixture (`T6`).
7. Run the profiler, `ruff`, `lint-imports`, `check_ci.py`, `mypy`, and `pytest`, and verify outputs (`T7`).
