.PHONY: setup setup-server setup-web dev \
	lint lint-server lint-web \
	typecheck typecheck-server typecheck-web \
	test test-server test-web \
	e2e audit audit-server audit-web \
	ci ci-full \
	profile migrate seed-synthetic seed-real submit backtest

setup: setup-server setup-web

setup-server:
	cd server && uv sync --locked

setup-web:
	cd web && pnpm install --frozen-lockfile

dev:
	@echo "Starting API on :8000 and web on :3000..."
	@bash -c 'trap "kill 0" EXIT; (cd server && uv run uvicorn app.main:app --reload --port 8000) & (cd web && pnpm dev --port 3000) & wait'

lint: lint-server lint-web

lint-server:
	cd server && uv run ruff check . ../scripts/check_ci.py && uv run ruff format --check . ../scripts/check_ci.py && uv run lint-imports && uv run python ../scripts/check_ci.py

lint-web:
	cd web && pnpm lint && pnpm exec prettier --check .

typecheck: typecheck-server typecheck-web

typecheck-server:
	cd server && uv run mypy app cli engine tests

typecheck-web:
	cd web && pnpm exec next typegen && pnpm exec tsc --noEmit

test: test-server test-web

test-server:
	cd server && uv run pytest

test-web:
	cd web && pnpm test

e2e:
	cd web && pnpm exec playwright test

audit: audit-server audit-web

audit-server:
	cd server && uv run pip-audit

audit-web:
	cd web && pnpm audit --audit-level high --prod

ci: lint typecheck test audit

ci-full: ci e2e

# --- Stubs for later prompts (must fail non-zero until implemented) ---

profile:
	cd server && uv run python -m cli.profile

migrate:
	cd server && uv run alembic upgrade head

seed-synthetic:
	cd server && uv run python -m cli.seed_synthetic

seed-real:
	cd server && uv run python -m cli.seed_real

submit:
	@echo "not implemented yet (Prompt 4B)" >&2
	@exit 1

backtest:
	@echo "not implemented yet (Prompt 9)" >&2
	@exit 1
