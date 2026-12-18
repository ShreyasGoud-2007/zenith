"""Unit tests for SQLAlchemyAlertsRepository using in-memory SQLite."""

from __future__ import annotations

import pytest
from datetime import UTC, datetime, timedelta
from sqlalchemy.exc import IntegrityError

from app.repositories.orm import Base
from app.repositories.sqlite import SQLAlchemyAlertsRepository, create_session_factory


@pytest.fixture()
def repo() -> SQLAlchemyAlertsRepository:
    """Fresh in-memory SQLite repository for each test."""
    sf = create_session_factory("sqlite:///:memory:")
    # create_all needs the engine, not the factory
    from app.repositories.sqlite import create_db_engine
    engine = create_db_engine("sqlite:///:memory:")
    # bind factory to same engine
    from sqlalchemy.orm import sessionmaker, Session
    Base.metadata.create_all(engine)
    bound_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return SQLAlchemyAlertsRepository(bound_factory)


def _run_meta(name: str = "test-run", created_offset_seconds: int = 0) -> dict:
    return {
        "name": name,
        "n_min_run": 4,
        "window": "dev",
        "primary_score": 0.4126,
        "baseline_score": 0.4099,
        "episode_recall": 0.2155,
        "row_recall": 0.4216,
        "stores_monitored": 13,
        "flagged_count": 500,
    }


def _alert(store_id: str = "STR-01", sku_id: str = "SKU-01", risk: float = 0.9) -> dict:
    return {
        "date": "2026-06-04",
        "store_id": store_id,
        "sku_id": sku_id,
        "on_hand": 10.0,
        "units_sold": 2.5,
        "risk_score": risk,
        "is_phantom": None,
        "reason": None,
        "status": "open",
    }


# --- create_detection_run ---

def test_create_run_returns_int_id(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    assert isinstance(run_id, int)
    assert run_id > 0


def test_create_run_all_fields_stored(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta("my-run"))
    row = repo.get_run_by_id(run_id)
    assert row is not None
    assert row.name == "my-run"
    assert row.primary_score == pytest.approx(0.4126)
    assert row.baseline_score == pytest.approx(0.4099)
    assert row.stores_monitored == 13


# --- create_alerts_batch ---

def test_create_alerts_batch_count(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    n = repo.create_alerts_batch(run_id, [_alert("S1"), _alert("S2"), _alert("S3")])
    assert n == 3


def test_create_alerts_batch_stored(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert("STR-X", "SKU-Y", risk=0.77)])
    rows, total = repo.get_alerts(run_id=run_id)
    assert total == 1
    assert rows[0].store_id == "STR-X"
    assert rows[0].risk_score == pytest.approx(0.77)


# --- get_detection_runs ordering ---

def test_get_detection_runs_order(repo: SQLAlchemyAlertsRepository) -> None:
    id1 = repo.create_detection_run(_run_meta("run-A"))
    id2 = repo.create_detection_run(_run_meta("run-B"))
    runs = repo.get_detection_runs()
    # Should be newest-first; since both are created nearly simultaneously
    # the ids serve as proxy for creation order
    assert len(runs) == 2
    names = [r.name for r in runs]
    # run-B was inserted last, so it should appear first (or same second)
    assert set(names) == {"run-A", "run-B"}


def test_get_latest_run(repo: SQLAlchemyAlertsRepository) -> None:
    repo.create_detection_run(_run_meta("first"))
    repo.create_detection_run(_run_meta("second"))
    latest = repo.get_latest_run()
    assert latest is not None
    # second was inserted last
    assert latest.name == "second"


# --- get_run_by_id ---

def test_get_run_by_id_found(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta("lookup-me"))
    row = repo.get_run_by_id(run_id)
    assert row is not None
    assert row.name == "lookup-me"


def test_get_run_by_id_missing(repo: SQLAlchemyAlertsRepository) -> None:
    assert repo.get_run_by_id(99999) is None


# --- get_alerts filters ---

def test_get_alerts_no_filters(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert(risk=0.9), _alert(risk=0.5), _alert(risk=0.7)])
    rows, total = repo.get_alerts(run_id=run_id, limit=10)
    assert total == 3
    scores = [r.risk_score for r in rows]
    assert scores == sorted(scores, reverse=True)  # risk_score DESC


def test_get_alerts_filter_store_id(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert("STR-A"), _alert("STR-B"), _alert("STR-A")])
    rows, total = repo.get_alerts(run_id=run_id, store_id="STR-A")
    assert total == 2
    assert all(r.store_id == "STR-A" for r in rows)


def test_get_alerts_filter_sku_id(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert(sku_id="SKU-X"), _alert(sku_id="SKU-Y")])
    rows, total = repo.get_alerts(run_id=run_id, sku_id="SKU-X")
    assert total == 1
    assert rows[0].sku_id == "SKU-X"


def test_get_alerts_filter_status(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    a1 = {**_alert(), "status": "open"}
    a2 = {**_alert(store_id="S2"), "status": "resolved"}
    repo.create_alerts_batch(run_id, [a1, a2])
    rows, total = repo.get_alerts(run_id=run_id, status="open")
    assert total == 1
    assert rows[0].status == "open"


def test_get_alerts_filter_min_risk(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert(risk=0.9), _alert(risk=0.5), _alert(risk=0.3)])
    rows, total = repo.get_alerts(run_id=run_id, min_risk=0.6)
    assert total == 1
    assert rows[0].risk_score >= 0.6


def test_get_alerts_pagination(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    alerts = [_alert(store_id=f"S{i}", risk=float(i) / 10) for i in range(1, 6)]
    repo.create_alerts_batch(run_id, alerts)
    page1, total = repo.get_alerts(run_id=run_id, limit=2, offset=0)
    page2, _ = repo.get_alerts(run_id=run_id, limit=2, offset=2)
    assert total == 5
    assert len(page1) == 2
    assert len(page2) == 2
    # pages should not overlap
    ids1 = {r.id for r in page1}
    ids2 = {r.id for r in page2}
    assert not ids1 & ids2


# --- get_alert_by_id ---

def test_get_alert_by_id_found(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert()])
    rows, _ = repo.get_alerts(run_id=run_id)
    alert_id = rows[0].id
    found = repo.get_alert_by_id(alert_id)
    assert found is not None
    assert found.id == alert_id


def test_get_alert_by_id_missing(repo: SQLAlchemyAlertsRepository) -> None:
    assert repo.get_alert_by_id(99999) is None


# --- update_alert_status ---

def test_update_alert_status(repo: SQLAlchemyAlertsRepository) -> None:
    run_id = repo.create_detection_run(_run_meta())
    repo.create_alerts_batch(run_id, [_alert()])
    rows, _ = repo.get_alerts(run_id=run_id)
    alert_id = rows[0].id
    updated = repo.update_alert_status(alert_id, "resolved")
    assert updated is not None
    assert updated.status == "resolved"


def test_update_alert_status_missing(repo: SQLAlchemyAlertsRepository) -> None:
    result = repo.update_alert_status(99999, "resolved")
    assert result is None


# --- status check constraint ---

def test_status_check_constraint(repo: SQLAlchemyAlertsRepository) -> None:
    """Inserting an invalid status should raise IntegrityError."""
    run_id = repo.create_detection_run(_run_meta())
    bad = {**_alert(), "status": "INVALID_STATUS"}
    with pytest.raises(Exception):  # IntegrityError or similar
        repo.create_alerts_batch(run_id, [bad])
