"""Unit tests for the minimal health endpoint and settings validation."""

import pytest
from app.main import create_app
from app.settings import SettingsError, get_settings
from fastapi.testclient import TestClient


def test_healthz_returns_no_data(monkeypatch: pytest.MonkeyPatch) -> None:
    """GET /healthz succeeds with HTTP 204 and an empty body."""
    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
    monkeypatch.setenv("SESSION_SECRET", "test-only-placeholder-secret-32-chars")

    with TestClient(create_app()) as client:
        response = client.get("/healthz")

    assert response.status_code == 204
    assert response.content == b""


def test_missing_required_setting_fails_clearly(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pytest.TempPathFactory,
) -> None:
    """get_settings raises SettingsError naming missing fields without leaking values."""
    get_settings.cache_clear()
    monkeypatch.chdir(tmp_path)  # type: ignore[arg-type]
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SESSION_SECRET", raising=False)

    with pytest.raises(SettingsError) as exc_info:
        get_settings()

    message = str(exc_info.value)
    assert "SESSION_SECRET" in message
    assert "DATABASE_URL" in message
