"""Integration tests for the alerts API endpoints."""

from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker, Session

from app.main import create_app
from app.repositories.orm import Base
from app.repositories.sqlite import (
    SQLAlchemyAlertsRepository,
    create_db_engine,
    create_session_factory,
)
from app.settings import Settings


def _make_settings(db_path: str) -> Settings:
    db_url = f"sqlite:///{db_path}"
    return Settings(  # type: ignore[call-arg]
        APP_ENV="test",
        DATABASE_URL=db_url,
        SESSION_SECRET="test-only-placeholder-secret-32-chars",
    )


def _seed_db(db_path: str) -> None:
    """Create schema and seed one run + 3 alerts into the file-based SQLite DB."""
    db_url = f"sqlite:///{db_path}"
    engine = create_db_engine(db_url)
    Base.metadata.create_all(engine)
    sf = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    repo = SQLAlchemyAlertsRepository(sf)
    run_id = repo.create_detection_run({
        "name": "test-run-1",
        "n_min_run": 4,
        "window": "dev",
        "primary_score": 0.4126,
        "baseline_score": 0.4099,
        "episode_recall": 0.2155,
        "row_recall": 0.4216,
        "stores_monitored": 13,
        "flagged_count": 50,
    })
    repo.create_alerts_batch(run_id, [
        {"date": "2026-06-04", "store_id": "STR-01", "sku_id": "SKU-A", "on_hand": 10.0,
         "units_sold": 2.0, "risk_score": 0.95, "is_phantom": None, "reason": None, "status": "open"},
        {"date": "2026-06-04", "store_id": "STR-01", "sku_id": "SKU-B", "on_hand": 5.0,
         "units_sold": 1.0, "risk_score": 0.80, "is_phantom": None, "reason": None, "status": "open"},
        {"date": "2026-06-05", "store_id": "STR-02", "sku_id": "SKU-C", "on_hand": 20.0,
         "units_sold": 3.0, "risk_score": 0.60, "is_phantom": None, "reason": None, "status": "resolved"},
    ])
    engine.dispose()


@pytest.fixture()
def client() -> TestClient:
    """TestClient with a fresh file-based SQLite database, pre-seeded with one run."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        _seed_db(db_path)
        settings = _make_settings(db_path)
        app = create_app(settings)
        with TestClient(app) as c:
            yield c  # type: ignore[misc]
    finally:
        try:
            os.unlink(db_path)
        except OSError:
            pass


@pytest.fixture()
def empty_client() -> TestClient:
    """TestClient with an empty database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        settings = _make_settings(db_path)
        app = create_app(settings)
        with TestClient(app) as c:
            yield c  # type: ignore[misc]
    finally:
        try:
            os.unlink(db_path)
        except OSError:
            pass


# --- /healthz ---

def test_healthz_still_204(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 204
    assert resp.content == b""


# --- GET /api/runs ---

def test_runs_empty(empty_client: TestClient) -> None:
    resp = empty_client.get("/api/runs")
    assert resp.status_code == 200
    assert resp.json() == []


def test_runs_returns_list(client: TestClient) -> None:
    resp = client.get("/api/runs")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["name"] == "test-run-1"
    assert data[0]["primary_score"] == pytest.approx(0.4126)
    assert data[0]["baseline_score"] == pytest.approx(0.4099)


# --- GET /api/summary ---

def test_summary_latest(client: TestClient) -> None:
    resp = client.get("/api/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_name"] == "test-run-1"
    assert body["total_alerts"] == 3
    assert body["open_alerts"] == 2
    assert body["resolved_alerts"] == 1
    assert body["false_positive_alerts"] == 0


def test_summary_by_run_id(client: TestClient) -> None:
    runs = client.get("/api/runs").json()
    run_id = runs[0]["id"]
    resp = client.get(f"/api/summary?run_id={run_id}")
    assert resp.status_code == 200
    assert resp.json()["run_id"] == run_id


def test_summary_not_found(client: TestClient) -> None:
    resp = client.get("/api/summary?run_id=99999")
    assert resp.status_code == 404


def test_summary_no_runs_404(empty_client: TestClient) -> None:
    resp = empty_client.get("/api/summary")
    assert resp.status_code == 404


# --- GET /api/alerts ---

def test_alerts_default(client: TestClient) -> None:
    resp = client.get("/api/alerts")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_count"] == 3
    assert len(body["alerts"]) == 3
    # sorted by risk_score desc
    scores = [a["risk_score"] for a in body["alerts"]]
    assert scores == sorted(scores, reverse=True)


def test_alerts_filter_store(client: TestClient) -> None:
    resp = client.get("/api/alerts?store_id=STR-01")
    body = resp.json()
    assert body["total_count"] == 2
    assert all(a["store_id"] == "STR-01" for a in body["alerts"])


def test_alerts_filter_sku(client: TestClient) -> None:
    resp = client.get("/api/alerts?sku_id=SKU-A")
    body = resp.json()
    assert body["total_count"] == 1
    assert body["alerts"][0]["sku_id"] == "SKU-A"


def test_alerts_filter_status(client: TestClient) -> None:
    resp = client.get("/api/alerts?status=resolved")
    body = resp.json()
    assert body["total_count"] == 1
    assert body["alerts"][0]["status"] == "resolved"


def test_alerts_filter_min_risk(client: TestClient) -> None:
    resp = client.get("/api/alerts?min_risk=0.85")
    body = resp.json()
    assert body["total_count"] == 1
    assert body["alerts"][0]["risk_score"] >= 0.85


def test_alerts_pagination(client: TestClient) -> None:
    resp = client.get("/api/alerts?limit=2&offset=0")
    body = resp.json()
    assert body["total_count"] == 3
    assert body["returned_count"] == 2
    assert body["limit"] == 2
    assert body["offset"] == 0


def test_alerts_invalid_status(client: TestClient) -> None:
    resp = client.get("/api/alerts?status=BOGUS")
    assert resp.status_code == 422


def test_alerts_limit_exceeded(client: TestClient) -> None:
    resp = client.get("/api/alerts?limit=101")
    assert resp.status_code == 422


# --- PATCH /api/alerts/{alert_id} ---

def _get_first_alert_id(client: TestClient) -> int:
    return client.get("/api/alerts").json()["alerts"][0]["id"]


def test_patch_status_valid(client: TestClient) -> None:
    alert_id = _get_first_alert_id(client)
    resp = client.patch(f"/api/alerts/{alert_id}", json={"status": "resolved"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "resolved"
    assert resp.json()["id"] == alert_id


def test_patch_status_invalid(client: TestClient) -> None:
    alert_id = _get_first_alert_id(client)
    resp = client.patch(f"/api/alerts/{alert_id}", json={"status": "WRONG"})
    assert resp.status_code == 422


def test_patch_missing_alert(client: TestClient) -> None:
    resp = client.patch("/api/alerts/99999", json={"status": "resolved"})
    assert resp.status_code == 404


def test_patch_extra_field_forbidden(client: TestClient) -> None:
    alert_id = _get_first_alert_id(client)
    resp = client.patch(f"/api/alerts/{alert_id}", json={"status": "open", "evil": "field"})
    assert resp.status_code == 422
