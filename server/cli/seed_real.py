"""CLI entrypoint (`make seed-real`) to ingest all tabular files from `data/raw/`."""

from __future__ import annotations

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config
from app.domain.models import SourceKind
from app.repositories.sqlite import (
    SQLAlchemyAuditRepository,
    SQLAlchemySystemMetadataRepository,
    create_session_factory,
)
from app.services.ingest.pipeline import QualityGateError, ingest_file
from app.services.ingest.safety import UploadSafetyError
from app.settings import get_database_url

TABULAR_EXTENSIONS = {".csv", ".tsv", ".parquet", ".pq"}


def _run_migrations(database_url: str) -> None:
    server_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(server_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(server_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")


def main() -> int:
    """Ingest every tabular file in `data/raw/` through the adapter registry."""
    parser = argparse.ArgumentParser(description="Ingest real files from data/raw/.")
    parser.add_argument(
        "--admin-override",
        action="store_true",
        help="Allow admin quality-gate override (requires --actor-user-id).",
    )
    parser.add_argument("--actor-user-id", type=str, default=None, help="Admin user id for audit.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    raw_dir = repo_root / "data" / "raw"
    files = sorted(
        p
        for p in raw_dir.iterdir()
        if p.is_file() and p.name != ".gitkeep" and p.suffix.lower() in TABULAR_EXTENSIONS
    )
    if not files:
        print("No tabular data files found in data/raw/ (nothing ingested).")
        return 1

    database_url = get_database_url()
    _run_migrations(database_url)
    session_factory = create_session_factory(database_url)
    meta_repo = SQLAlchemySystemMetadataRepository(session_factory)
    audit_repo = SQLAlchemyAuditRepository(session_factory)

    ingested = skipped = failed = 0
    for file_path in files:
        try:
            outcome = ingest_file(
                file_path,
                metadata_repo=meta_repo,
                audit_repo=audit_repo,
                raw_store_dir=repo_root / "data" / "raw_store",
                parquet_dir=repo_root / "data" / "parquet",
                reports_dir=repo_root / "reports",
                source_kind=SourceKind.REAL,
                admin_override=bool(args.admin_override),
                override_actor_user_id=args.actor_user_id,
            )
            print(f"{file_path.name}: {outcome.status} - {outcome.message}")
            ingested += 1
        except (UploadSafetyError, QualityGateError) as exc:
            print(f"{file_path.name}: skipped - {exc}")
            skipped += 1
        except Exception as exc:
            print(f"{file_path.name}: failed - {exc}")
            failed += 1
    print(f"\nDone: {ingested} ingested, {skipped} skipped, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
