"""Tests that engine/ imports nothing from app/ or any forbidden module."""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2] / "engine"
SERVER_DIR = Path(__file__).resolve().parents[2]
VENV_LINT = SERVER_DIR / ".venv" / "Scripts" / "lint-imports"

FORBIDDEN_TOP_LEVEL = frozenset({"app", "socket", "urllib3", "aiohttp", "requests", "httpx"})
FORBIDDEN_PATTERNS = frozenset({"time.time", "datetime.datetime.now"})


def _read_source(path: Path) -> str:
    """Read source, stripping UTF-8 BOM if present."""
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")  # strips BOM
    return text


def _collect_imports(source: str) -> list[str]:
    tree = ast.parse(source)
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.append(node.module.split(".")[0])
    return names


def _collect_attribute_calls(source: str) -> list[str]:
    tree = ast.parse(source)
    calls: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Attribute):
                inner = node.value
                if isinstance(inner.value, ast.Name):
                    calls.append(f"{inner.value.id}.{inner.attr}.{node.attr}")
            elif isinstance(node.value, ast.Name):
                calls.append(f"{node.value.id}.{node.attr}")
    return calls


@pytest.mark.parametrize("py_file", list(ENGINE_DIR.glob("*.py")))
def test_no_forbidden_imports(py_file: Path) -> None:
    source = _read_source(py_file)
    imports = _collect_imports(source)
    violations = [i for i in imports if i in FORBIDDEN_TOP_LEVEL]
    assert violations == [], f"{py_file.name} imports forbidden module(s): {violations}"


@pytest.mark.parametrize("py_file", list(ENGINE_DIR.glob("*.py")))
def test_no_wall_clock_calls(py_file: Path) -> None:
    source = _read_source(py_file)
    calls = _collect_attribute_calls(source)
    violations = [c for c in calls if any(pat in c for pat in FORBIDDEN_PATTERNS)]
    assert violations == [], f"{py_file.name} uses forbidden clock call(s): {violations}"


def test_import_linter_engine_isolated() -> None:
    # Use sys.executable so the venv Python and its entry points are found.
    result = subprocess.run(
        [sys.executable, "-c", "from importlinter.cli import lint_imports_command; lint_imports_command(standalone_mode=True)"],
        cwd=str(SERVER_DIR),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"import-linter failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )

