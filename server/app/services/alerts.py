"""Alerts service — thin orchestration between routers and the alerts repository."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker, Session

from app.repositories.sqlite import SQLAlchemyAlertsRepository

VALID_STATUSES = frozenset({"open", "resolved", "false_positive"})


def _run_to_dict(row: Any) -> dict[str, Any]:
    """Convert a DetectionRunORM row to a plain dict."""
    return {
        "id": row.id,
        "name": row.name,
        "n_min_run": row.n_min_run,
        "window": row.window,
        "primary_score": row.primary_score,
        "baseline_score": row.baseline_score,
        "episode_recall": row.episode_recall,
        "row_recall": row.row_recall,
        "stores_monitored": row.stores_monitored,
        "flagged_count": row.flagged_count,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _alert_to_dict(row: Any) -> dict[str, Any]:
    """Convert an AlertORM row to a plain dict."""
    return {
        "id": row.id,
        "run_id": row.run_id,
        "date": row.date,
        "store_id": row.store_id,
        "sku_id": row.sku_id,
        "on_hand": row.on_hand,
        "units_sold": row.units_sold,
        "risk_score": row.risk_score,
        "is_phantom": row.is_phantom,
        "reason": row.reason,
        "status": row.status,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


class AlertsService:
    """Orchestration layer for detection run and alert operations."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._repo = SQLAlchemyAlertsRepository(session_factory)

    def list_runs(self) -> list[dict[str, Any]]:
        """Return all detection runs newest-first."""
        return [_run_to_dict(r) for r in self._repo.get_detection_runs()]

    def get_summary(self, run_id: int | None = None) -> dict[str, Any]:
        """Return KPI summary for the specified run, or the latest run."""
        if run_id is not None:
            run = self._repo.get_run_by_id(run_id)
            if run is None:
                raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        else:
            run = self._repo.get_latest_run()
            if run is None:
                raise HTTPException(status_code=404, detail="No detection runs found")

        alerts, total = self._repo.get_alerts(run_id=run.id, limit=10000, offset=0)
        status_counts: dict[str, int] = {"open": 0, "resolved": 0, "false_positive": 0}
        for a in alerts:
            if a.status in status_counts:
                status_counts[a.status] += 1

        return {
            "run_id": run.id,
            "run_name": run.name,
            "primary_score": run.primary_score,
            "baseline_score": run.baseline_score,
            "row_recall": run.row_recall,
            "episode_recall": run.episode_recall,
            "stores_monitored": run.stores_monitored,
            "total_alerts": total,
            "open_alerts": status_counts["open"],
            "resolved_alerts": status_counts["resolved"],
            "false_positive_alerts": status_counts["false_positive"],
            "created_at": run.created_at.isoformat() if run.created_at else None,
        }

    def list_alerts(
        self,
        *,
        run_id: int | None = None,
        store_id: str | None = None,
        sku_id: str | None = None,
        status: str | None = None,
        min_risk: float | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Return paginated alerts. If run_id is None, uses latest run."""
        effective_run_id = run_id
        if effective_run_id is None:
            latest = self._repo.get_latest_run()
            if latest is not None:
                effective_run_id = latest.id

        rows, total = self._repo.get_alerts(
            run_id=effective_run_id,
            store_id=store_id,
            sku_id=sku_id,
            status=status,
            min_risk=min_risk,
            limit=limit,
            offset=offset,
        )
        return {
            "alerts": [_alert_to_dict(r) for r in rows],
            "total_count": total,
            "limit": limit,
            "offset": offset,
            "returned_count": len(rows),
        }

    def patch_alert_status(self, alert_id: int, new_status: str) -> dict[str, Any]:
        """Update alert status and return updated alert dict."""
        if new_status not in VALID_STATUSES:
            raise HTTPException(
                status_code=422,
                detail=f"status must be one of: {sorted(VALID_STATUSES)}",
            )
        updated = self._repo.update_alert_status(alert_id, new_status)
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
        return _alert_to_dict(updated)
