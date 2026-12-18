"""Verify the detection engine imports cleanly without loading the web app."""

import sys


def test_engine_imports_without_app() -> None:
    """Importing `engine` must not trigger importing `app`."""
    for name in list(sys.modules):
        if (
            name == "app"
            or name.startswith("app.")
            or name == "engine"
            or name.startswith("engine.")
        ):
            del sys.modules[name]

    import engine  # noqa: F401

    imported_app_modules = [m for m in sys.modules if m == "app" or m.startswith("app.")]
    assert imported_app_modules == []
