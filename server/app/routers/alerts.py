"""Alerts API router — 4 endpoints for detection runs and alert management."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field, field_validator

from app.services.alerts import AlertsService, VALID_STATUSES

router = APIRouter(tags=["alerts"])


def _get_service(request: Request) -> AlertsService:
    """Create AlertsService from app.state.session_factory."""
    return AlertsService(request.app.state.session_factory)


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class AlertStatusUpdate(BaseModel):
    """Request body for PATCH /api/alerts/{alert_id}."""

    model_config = {"extra": "forbid"}

    status: str = Field(..., description="New status: open, resolved, or false_positive")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"status must be one of: {sorted(VALID_STATUSES)}")
        return v


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/runs")
def list_runs(request: Request) -> Any:
    """List all detection runs, newest first."""
    svc = _get_service(request)
    return svc.list_runs()


@router.get("/summary")
def get_summary(
    request: Request,
    run_id: Annotated[int | None, Query(description="Run ID; omit for latest")] = None,
) -> Any:
    """Return KPI summary for the latest (or specified) detection run."""
    svc = _get_service(request)
    return svc.get_summary(run_id=run_id)


@router.get("/alerts")
def list_alerts(
    request: Request,
    run_id: Annotated[int | None, Query()] = None,
    store_id: Annotated[str | None, Query()] = None,
    sku_id: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    min_risk: Annotated[float | None, Query(ge=0.0, le=1.0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Any:
    """Return filtered, paginated alerts sorted by risk_score descending."""
    if status is not None and status not in VALID_STATUSES:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail=f"status must be one of: {sorted(VALID_STATUSES)}")
    svc = _get_service(request)
    return svc.list_alerts(
        run_id=run_id,
        store_id=store_id,
        sku_id=sku_id,
        status=status,
        min_risk=min_risk,
        limit=limit,
        offset=offset,
    )


@router.patch("/alerts/{alert_id}")
def patch_alert_status(
    alert_id: int,
    body: AlertStatusUpdate,
    request: Request,
) -> Any:
    """Update the status of an alert (open / resolved / false_positive)."""
    svc = _get_service(request)
    return svc.patch_alert_status(alert_id, body.status)
