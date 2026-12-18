"""Unit tests for the new column aliases added to schema_map.yaml."""

import importlib.util
import sys
import types
from pathlib import Path

# ---------------------------------------------------------------------------
# Bootstrap: load registry.py without triggering app.services.ingest.__init__
# (which pulls in pipeline.py → SQLAlchemy, which may not be installed here).
# Strategy: pre-register stub package entries in sys.modules so Python never
# executes the real __init__.py files, then load safety.py and registry.py
# directly by file path.
# ---------------------------------------------------------------------------

_server_dir = Path(__file__).resolve().parents[2]  # …/server/


def _load_module_from_file(dotted_name: str, file_path: Path) -> types.ModuleType:
    """Load a Python source file as a named module without running any __init__.py."""
    spec = importlib.util.spec_from_file_location(dotted_name, file_path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[dotted_name] = mod  # register before exec to handle circular refs
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


# Register stub packages so their __init__.py files are never executed.
# For package stubs, set __path__ to the real directory so that sub-package
# imports (e.g. app.domain) continue to work in the same pytest session.
for _pkg in ("app", "app.services", "app.services.ingest"):
    if _pkg not in sys.modules:
        _stub = types.ModuleType(_pkg)
        # Reconstruct the filesystem path: replace dots with separators.
        _pkg_path = _server_dir / Path(_pkg.replace(".", "/"))
        _stub.__path__ = [str(_pkg_path)]  # type: ignore[attr-defined]
        _stub.__package__ = _pkg
        sys.modules[_pkg] = _stub

# Load safety.py (no heavy deps) then registry.py.
_load_module_from_file(
    "app.services.ingest.safety",
    _server_dir / "app" / "services" / "ingest" / "safety.py",
)
_registry_mod = _load_module_from_file(
    "app.services.ingest.registry",
    _server_dir / "app" / "services" / "ingest" / "registry.py",
)

load_schema_map = _registry_mod.load_schema_map


def _schema_map():
    """Load the default schema_map.yaml once per test call."""
    return load_schema_map()


# ---------------------------------------------------------------------------
# New alias: on_hand_eod → on_hand
# ---------------------------------------------------------------------------


def test_on_hand_eod_resolves_to_on_hand() -> None:
    """on_hand_eod should resolve to the on_hand canonical field."""
    schema_map = _schema_map()
    result = schema_map.resolve_column("on_hand", ["on_hand_eod"])
    assert result == "on_hand_eod"


# ---------------------------------------------------------------------------
# New alias: unit_price_inr → unit_price
# ---------------------------------------------------------------------------


def test_unit_price_inr_resolves_to_unit_price() -> None:
    """unit_price_inr should resolve to the unit_price canonical field."""
    schema_map = _schema_map()
    result = schema_map.resolve_column("unit_price", ["unit_price_inr"])
    assert result == "unit_price_inr"


# ---------------------------------------------------------------------------
# New alias: unit_margin_inr → unit_margin
# ---------------------------------------------------------------------------


def test_unit_margin_inr_resolves_to_unit_margin() -> None:
    """unit_margin_inr should resolve to the unit_margin canonical field."""
    schema_map = _schema_map()
    result = schema_map.resolve_column("unit_margin", ["unit_margin_inr"])
    assert result == "unit_margin_inr"


# ---------------------------------------------------------------------------
# New canonical key: unit_cost with aliases unit_cost and unit_cost_inr
# ---------------------------------------------------------------------------


def test_unit_cost_inr_resolves_to_unit_cost() -> None:
    """unit_cost_inr should resolve to the unit_cost canonical field."""
    schema_map = _schema_map()
    result = schema_map.resolve_column("unit_cost", ["unit_cost_inr"])
    assert result == "unit_cost_inr"


def test_unit_cost_canonical_key_exists() -> None:
    """The unit_cost key should map to exactly ('unit_cost', 'unit_cost_inr')."""
    schema_map = _schema_map()
    assert schema_map.column_aliases.get("unit_cost") == ("unit_cost", "unit_cost_inr")


# ---------------------------------------------------------------------------
# Regression: existing on_hand aliases must still work
# ---------------------------------------------------------------------------


def test_existing_on_hand_aliases_still_work() -> None:
    """Adding on_hand_eod must not break any pre-existing on_hand aliases."""
    schema_map = _schema_map()
    existing_aliases = ["on_hand", "stock", "inventory", "stock_qty", "on_hand_qty"]
    for alias in existing_aliases:
        result = schema_map.resolve_column("on_hand", [alias])
        assert result == alias, f"Alias '{alias}' no longer resolves for on_hand"


def test_new_aliases_do_not_break_existing_ones() -> None:
    """The full set of on_hand aliases (old + new) must all resolve correctly."""
    schema_map = _schema_map()
    all_aliases = ["on_hand", "stock", "inventory", "stock_qty", "on_hand_qty", "on_hand_eod"]
    for alias in all_aliases:
        result = schema_map.resolve_column("on_hand", [alias])
        assert result == alias, f"Alias '{alias}' failed to resolve for on_hand"
