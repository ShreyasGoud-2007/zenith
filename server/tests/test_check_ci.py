"""Tests for scripts/check_ci.py workflow validator."""

import importlib.util
from pathlib import Path
from types import ModuleType


def _load_check_ci() -> ModuleType:
    script_path = Path(__file__).resolve().parents[2] / "scripts" / "check_ci.py"
    spec = importlib.util.spec_from_file_location("check_ci", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_repo_ci_workflow_is_valid() -> None:
    """The repository's .github/workflows/ci.yml passes check_ci.py."""
    check_ci = _load_check_ci()
    assert check_ci.main() == 0


def test_unpinned_action_is_rejected(tmp_path: Path) -> None:
    """An unpinned uses: tag fails validation."""
    check_ci = _load_check_ci()
    bad_wf = tmp_path / "bad.yml"
    bad_wf.write_text(
        "name: bad\n"
        "permissions:\n  contents: read\n"
        "jobs:\n"
        "  server:\n"
        "    runs-on: ubuntu-24.04\n"
        "    timeout-minutes: 10\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "  ci-green:\n"
        "    if: always()\n"
        "    needs: [server]\n"
        "    runs-on: ubuntu-24.04\n"
        "    timeout-minutes: 5\n"
        "    steps:\n"
        "      - run: echo ok\n",
        encoding="utf-8",
    )
    errors = check_ci.validate_workflow(bad_wf, {"setup-server"}, {"server", "ci-green"})
    assert any("40-hex SHA" in e for e in errors)
