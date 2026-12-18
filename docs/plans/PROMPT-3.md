# Plan — Prompt 3: Application database and repository interface

1. Inspect existing `server/` files, `settings.py`, `.importlinter`, and Alembic CLI (`T0`).
2. Add `DatabaseSettings` helper in `server/app/settings.py` so `alembic` reads `DATABASE_URL` via the single settings module (`RULES.md` §17).
3. Create `server/app/domain/scope.py` (`Scope`) and `server/app/domain/models.py` (domain entities and enums) (`T1`).
4. Create portable SQLAlchemy 2 ORM models (`server/app/repositories/orm.py`) for all 21 required tables, each with `source` (`synthetic`/`real`) (`T2`).
5. Set up Alembic (`server/alembic.ini`, `server/migrations/env.py`, `script.py.mako`, `0001_initial.py`) (`T2`).
6. Create repository Protocols (`base.py`), SQLAlchemy adapter (`sqlite.py`) enforcing `Scope` on every store-scoped method and no update/delete on `verdicts`/`audit_log`, plus `history.py` stub (`T3`–`T5`).
7. Update `Makefile` `migrate` target to run `alembic upgrade head`, add `server/tests/integration/test_scope_isolation.py`, and run all gates (`T6`–`T8`).
