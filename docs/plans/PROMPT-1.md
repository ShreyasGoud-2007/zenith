# Plan — Prompt 1: Scaffold, tooling, CI

1. Create repository layout from `README.md` §5.4 with `.gitkeep` in empty folders (`T1`).
2. Add `server/pyproject.toml` (`>=3.12`, pinned/locked via `uv`) with FastAPI, Pydantic v2, SQLAlchemy, Alembic, DuckDB, NumPy, pandas, PyArrow, Argon2, httpx, and strict dev tools (`T2`, `T4`).
3. Create minimal `server/app` (`settings.py`, `main.py` with `/healthz` returning no data), empty layer subpackages, `server/engine/__init__.py`, `server/.importlinter`, and unit tests (`T3`, `T4`).
4. Scaffold `web/` using `pnpm create next-app@latest` (App Router, TS strict, Tailwind, ESLint, no `src/`), plus `web/.nvmrc`, Vitest, and Playwright trivial passing tests (`T5`).
5. Write root `Makefile` with real `setup`/`dev`/`lint`/`typecheck`/`test`/`e2e`/`audit`/`ci`/`ci-full` targets and non-zero failing stubs for later prompts (`T6`).
6. Create `.env.example`, `.gitignore`, `.editorconfig`, `.pre-commit-config.yaml`, and append pre-commit install steps to `docs/SETUP.md` (`T7`, `T8`).
7. Create `.github/workflows/ci.yml` (pinned 40-char SHAs from `CI.md`), `.github/dependabot.yml`, and `scripts/check_ci.py` with tests (`T9`).
8. Prove `import-linter` catches a `server.engine -> server.app` violation and revert it (`T10`).
9. Run `make setup`, `make lint`, `make typecheck`, `make test` (and `actionlint`) and record exact versions in `docs/adr/0002-versions.md` (`T11`).
