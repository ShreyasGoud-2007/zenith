"""Unit tests for seed_real.py skip/error-handling behavior (Requirement 2)."""

from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch

import cli.seed_real as seed_mod
from app.services.ingest.safety import UploadSafetyError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_outcome(status: str = "completed", message: str = "ok") -> MagicMock:
    m = MagicMock()
    m.status = status
    m.message = message
    return m


def _run_main(side_effects: list, extra_argv: list[str] | None = None) -> tuple[int, str]:
    """Run seed_mod.main() with mocked infrastructure.

    Uses the real data/raw/ directory for file discovery (it always has tabular
    files), but replaces ingest_file, migrations, DB setup, and the database URL
    so no real I/O happens.

    ``side_effects`` is passed directly to ``patch.object(..., side_effect=...)``.
    When it is a list, mock exhausts it in order; when it is a single exception
    *instance* or *class*, mock raises it on every call.
    """
    sys.argv = ["seed_real"] + (extra_argv or [])

    import io

    captured = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = captured
    try:
        with (
            patch.object(seed_mod, "ingest_file", side_effect=side_effects),
            patch.object(seed_mod, "_run_migrations"),
            patch.object(seed_mod, "get_database_url", return_value="sqlite:///:memory:"),
            patch.object(seed_mod, "create_session_factory", return_value=MagicMock()),
            patch.object(seed_mod, "SQLAlchemySystemMetadataRepository", return_value=MagicMock()),
            patch.object(seed_mod, "SQLAlchemyAuditRepository", return_value=MagicMock()),
        ):
            rc = seed_mod.main()
    finally:
        sys.stdout = old_stdout

    return rc, captured.getvalue()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_skip_when_no_adapter_matched() -> None:
    """Every file raising UploadSafetyError is printed as 'skipped', exit code 0."""
    rc, out = _run_main(side_effects=UploadSafetyError("no adapter"))

    assert rc == 0
    assert "skipped - no adapter" in out


def test_continues_after_skip() -> None:
    """After a skip, remaining files are still processed."""
    # The real raw dir has ≥2 files; first raises UploadSafetyError, rest succeed.
    call_count: list[int] = [0]

    def side_effect(*_args: object, **_kwargs: object) -> MagicMock:
        call_count[0] += 1
        if call_count[0] == 1:
            raise UploadSafetyError("no adapter")
        return _mock_outcome()

    rc, out = _run_main(side_effects=side_effect)

    # At least one line is "skipped" and at least one is "completed"
    assert "skipped - no adapter" in out
    assert "completed - ok" in out
    assert rc == 0


def test_summary_line_printed() -> None:
    """The final summary line reports ingested / skipped / failed counts."""
    call_count: list[int] = [0]

    def side_effect(*_args: object, **_kwargs: object) -> MagicMock:
        call_count[0] += 1
        if call_count[0] == 1:
            raise UploadSafetyError("no adapter")
        return _mock_outcome()

    _rc, out = _run_main(side_effects=side_effect)

    # The summary line format is "\nDone: X ingested, Y skipped, Z failed."
    assert "Done:" in out
    assert "skipped" in out
    assert "ingested" in out
    assert "failed" in out
    # Specifically: 1 skip from first file, rest succeed → "1 skipped"
    assert "1 skipped" in out


def test_failed_gives_exit_code_1() -> None:
    """A generic RuntimeError (not UploadSafetyError) counts as a failure → exit 1."""
    rc, out = _run_main(side_effects=RuntimeError("disk exploded"))

    assert rc == 1
    assert "failed - disk exploded" in out


def test_exit_code_zero_with_only_skips() -> None:
    """When every file raises UploadSafetyError, exit code is 0 (skips are not failures)."""
    rc, out = _run_main(side_effects=UploadSafetyError("no adapter"))

    assert rc == 0
    assert "0 failed" in out
