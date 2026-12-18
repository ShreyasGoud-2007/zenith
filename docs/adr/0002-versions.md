# ADR 0002: Pinned Runtime and Tooling Versions

- **Status:** Accepted
- **Date:** 2026-12-17
- **Context:** `README.md` §5.1 requires pinning and locking toolchain and dependency versions at scaffold time (`server/uv.lock`, `web/pnpm-lock.yaml`, `web/.nvmrc`, and `web/package.json` `packageManager`).

## Decision

Record the exact installed versions resolved at Prompt 1 scaffold time:

### Core Runtimes & Package Managers
- **Python:** `3.13.7` locally (`requires-python = ">=3.12"`; CI runs `"3.12"`)
- **uv:** `0.11.28`
- **Node.js:** `24.19.0` (`web/.nvmrc`)
- **Corepack:** `0.35.0`
- **pnpm:** `12.29.0` (`web/package.json` `packageManager`: `pnpm@12.29.0`)

### Backend (`server/uv.lock`)
- **fastapi:** `0.168.1` (`starlette` `1.10.0`)
- **uvicorn:** `0.58.0`
- **pydantic:** `2.14.4` (`pydantic-settings` `2.16.4`)
- **sqlalchemy:** `2.1.10`
- **alembic:** `1.20.1`
- **duckdb:** `2.0.1`
- **numpy:** `2.5.5`
- **pandas:** `3.1.2`
- **pyarrow:** `26.0.1`
- **argon2-cffi:** `25.1.0`
- **httpx:** `0.29.0`
- **pytest:** `9.2.0`
- **hypothesis:** `6.177.1`
- **ruff:** `0.17.7`
- **mypy:** `2.5.0`
- **import-linter:** `2.18`
- **pip-audit:** `2.10.1`
- **pyyaml:** `6.0.5` (`types-pyyaml` `6.0.12.20261217`)

### Frontend (`web/pnpm-lock.yaml`)
- **next:** `16.5.2` (`eslint-config-next` `16.5.2`)
- **react / react-dom:** `19.3.1`
- **tailwindcss / @tailwindcss/turbopack:** `4.3.3`
- **vitest:** `5.1.2`
- **@playwright/test:** `1.66.0`
- **prettier:** `3.10.3`

### CI & Pre-commit Pins
- **gitleaks:** `8.30.1` (SHA-256 verified in `.github/workflows/ci.yml` and `.pre-commit-config.yaml`)
- **actionlint:** `v1.7.12` (`.pre-commit-config.yaml`)
- **GitHub Actions:** pinned to 40-char commit SHAs per `CI.md` §3 (`actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.4.2, `pnpm/action-setup` v6.1.1, `actions/setup-node` v7.2.0, `actions/upload-artifact` v7.0.2)

## Consequences

- Local installs (`uv sync --locked`, `pnpm install --frozen-lockfile`) and CI must reproduce these exact lockfiles.
- Any version upgrades arrive via explicit lockfile updates or Dependabot PRs (`.github/dependabot.yml`).
