"""SQLAlchemy 2 ORM models compatible with both SQLite and PostgreSQL."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarative class for all application ORM models."""


SOURCE_CHECK = "source IN ('synthetic', 'real')"


class UserORM(Base):
    """Application user accounts."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_users_source"),)

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StoreORM(Base):
    """Retail store master table."""

    __tablename__ = "stores"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_stores_source"),)

    store_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    store_format: Mapped[str] = mapped_column(String(64), nullable=False)
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class UserStoreAccessORM(Base):
    """Mapping from users to permitted store identifiers."""

    __tablename__ = "user_store_access"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_user_store_access_source"),)

    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        primary_key=True,
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SkuORM(Base):
    """Product SKU catalog table."""

    __tablename__ = "skus"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_skus_source"),)

    sku_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_margin: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class InviteORM(Base):
    """Single-use invite codes stored strictly as hashes."""

    __tablename__ = "invites"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_invites_source"),)

    invite_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    store_scope_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AccessRequestORM(Base):
    """Pending or reviewed access requests submitted without an invite code."""

    __tablename__ = "access_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'denied')",
            name="ck_access_requests_status",
        ),
        CheckConstraint(SOURCE_CHECK, name="ck_access_requests_source"),
    )

    request_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    assigned_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    assigned_store_scope_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reviewed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CandidateORM(Base):
    """Precomputed daily ranked candidates per store-SKU-date."""

    __tablename__ = "candidates"
    __table_args__ = (
        UniqueConstraint(
            "candidate_date", "store_id", "sku_id", name="uq_candidates_day_store_sku"
        ),
        Index("ix_candidates_store_date", "store_id", "candidate_date"),
        CheckConstraint(
            "scope_flag IN ('store_local', 'systemic')",
            name="ck_candidates_scope_flag",
        ),
        CheckConstraint(SOURCE_CHECK, name="ck_candidates_source"),
    )

    candidate_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    candidate_date: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="CASCADE"),
        nullable=False,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    candidate_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    onset_earliest: Mapped[date | None] = mapped_column(Date, nullable=True)
    onset_most_likely: Mapped[date | None] = mapped_column(Date, nullable=True)
    cause_hypotheses_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    scope_flag: Mapped[str] = mapped_column(String(16), nullable=False, default="store_local")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SystemicIssueORM(Base):
    """Chain-wide systemic issues routed to HQ queue (P1)."""

    __tablename__ = "systemic_issues"
    __table_args__ = (
        UniqueConstraint("issue_date", "sku_id", name="uq_systemic_day_sku"),
        CheckConstraint(SOURCE_CHECK, name="ck_systemic_issues_source"),
    )

    issue_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="CASCADE"),
        nullable=False,
    )
    affected_store_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    affected_store_count: Mapped[int] = mapped_column(Integer, nullable=False)
    onset_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    estimated_lost_units: Mapped[float] = mapped_column(Float, nullable=False)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DetectabilityORM(Base):
    """Per-SKU-store blind-spot detectability records (P3)."""

    __tablename__ = "detectability"
    __table_args__ = (
        UniqueConstraint("store_id", "sku_id", name="uq_detectability_store_sku"),
        Index("ix_detectability_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_detectability_source"),
    )

    record_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="CASCADE"),
        nullable=False,
    )
    expected_daily_demand: Mapped[float] = mapped_column(Float, nullable=False)
    days_to_detect: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_blind_spot: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    cycle_count_cadence_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class VerdictORM(Base):
    """Append-only manager verification verdicts."""

    __tablename__ = "verdicts"
    __table_args__ = (
        Index("ix_verdicts_store_date", "store_id", "verdict_date"),
        CheckConstraint(
            "reason_code IN ('found_phantom', 'shelf_fine', 'misplaced', 'delisted', 'skipped')",
            name="ck_verdicts_reason_code",
        ),
        CheckConstraint(SOURCE_CHECK, name="ck_verdicts_source"),
    )

    verdict_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    verdict_date: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="RESTRICT"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_role: Mapped[str] = mapped_column(String(32), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(32), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StockAdjustmentORM(Base):
    """Inventory correction rows linked to a confirmed phantom verdict."""

    __tablename__ = "stock_adjustments"
    __table_args__ = (
        Index("ix_stock_adjustments_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_stock_adjustments_source"),
    )

    adjustment_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("verdicts.verdict_id", ondelete="RESTRICT"),
        nullable=False,
    )
    adjustment_date: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="RESTRICT"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="RESTRICT"),
        nullable=False,
    )
    previous_on_hand: Mapped[float] = mapped_column(Float, nullable=False)
    new_on_hand: Mapped[float] = mapped_column(Float, nullable=False)
    is_reverted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ReorderSuggestionORM(Base):
    """Replenishment quantity proposals triggered on fix closure (P4)."""

    __tablename__ = "reorder_suggestions"
    __table_args__ = (
        Index("ix_reorder_suggestions_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_reorder_suggestions_source"),
    )

    suggestion_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("verdicts.verdict_id", ondelete="RESTRICT"),
        nullable=False,
    )
    suggestion_date: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="RESTRICT"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="RESTRICT"),
        nullable=False,
    )
    expected_daily_demand: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    suggested_qty: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecoveryTrackingORM(Base):
    """Post-fix measured recovery tracking (P4)."""

    __tablename__ = "recovery_tracking"
    __table_args__ = (
        Index("ix_recovery_tracking_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_recovery_tracking_source"),
    )

    tracking_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("verdicts.verdict_id", ondelete="RESTRICT"),
        nullable=False,
    )
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="RESTRICT"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="RESTRICT"),
        nullable=False,
    )
    fix_date: Mapped[date] = mapped_column(Date, nullable=False)
    window_days: Mapped[int] = mapped_column(Integer, nullable=False)
    observed_units: Mapped[float] = mapped_column(Float, nullable=False)
    expected_units: Mapped[float] = mapped_column(Float, nullable=False)
    recovery_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StoreHealthWeeklyORM(Base):
    """Weekly store health digest aggregates (P5)."""

    __tablename__ = "store_health_weekly"
    __table_args__ = (
        UniqueConstraint("week_start", "store_id", name="uq_store_health_week_store"),
        Index("ix_store_health_weekly_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_store_health_weekly_source"),
    )

    health_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        nullable=False,
    )
    phantom_rate_estimate: Mapped[float] = mapped_column(Float, nullable=False)
    phantom_rate_ci_low: Mapped[float] = mapped_column(Float, nullable=False)
    phantom_rate_ci_high: Mapped[float] = mapped_column(Float, nullable=False)
    trend_delta: Mapped[float] = mapped_column(Float, nullable=False)
    cause_mix_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)
    blind_spot_count: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ChartSeriesORM(Base):
    """Precomputed daily sales-vs-stock chart series for candidate SKUs."""

    __tablename__ = "chart_series"
    __table_args__ = (
        UniqueConstraint("series_date", "store_id", "sku_id", name="uq_chart_series_day_store_sku"),
        Index("ix_chart_series_store_sku", "store_id", "sku_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_chart_series_source"),
    )

    point_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    series_date: Mapped[date] = mapped_column(Date, nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        nullable=False,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="CASCADE"),
        nullable=False,
    )
    units_sold: Mapped[float | None] = mapped_column(Float, nullable=True)
    on_hand: Mapped[float | None] = mapped_column(Float, nullable=True)
    on_promo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    suspicion_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")


class FilterStateORM(Base):
    """Persisted incremental filter state per store-SKU."""

    __tablename__ = "filter_state"
    __table_args__ = (
        Index("ix_filter_state_store", "store_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_filter_state_source"),
    )

    store_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("stores.store_id", ondelete="CASCADE"),
        primary_key=True,
    )
    sku_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skus.sku_id", ondelete="CASCADE"),
        primary_key=True,
    )
    last_date: Mapped[date] = mapped_column(Date, nullable=False)
    posterior_phantom: Mapped[float] = mapped_column(Float, nullable=False)
    expected_demand: Mapped[float] = mapped_column(Float, nullable=False)
    silent_days: Mapped[int] = mapped_column(Integer, nullable=False)
    state_payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ConfigVersionORM(Base):
    """Versioned engine and policy configuration snapshots."""

    __tablename__ = "config_versions"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_config_versions_source"),)

    config_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditLogORM(Base):
    """Append-only hash-chained audit trail."""

    __tablename__ = "audit_log"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_audit_log_source"),)

    audit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    seq: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class IngestRunORM(Base):
    """Metadata and quality metrics for each ingest run."""

    __tablename__ = "ingest_runs"
    __table_args__ = (CheckConstraint(SOURCE_CHECK, name="ck_ingest_runs_source"),)

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    adapter_name: Mapped[str] = mapped_column(String(64), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(128), nullable=False)
    rows_in: Mapped[int] = mapped_column(Integer, nullable=False)
    rows_out: Mapped[int] = mapped_column(Integer, nullable=False)
    rows_quarantined: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    report_path: Mapped[str] = mapped_column(String(500), nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class QuarantineRowORM(Base):
    """Invalid input rows quarantined during ingest with explicit reason."""

    __tablename__ = "quarantine_rows"
    __table_args__ = (
        Index("ix_quarantine_rows_run_id", "run_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_quarantine_rows_source"),
    )

    quarantine_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("ingest_runs.run_id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionORM(Base):
    """Opaque server-side sessions (only SHA-256 hash of session id stored)."""

    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_user_id", "user_id"),
        CheckConstraint(SOURCE_CHECK, name="ck_sessions_source"),
    )

    session_hash: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    idle_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="synthetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DetectionRunORM(Base):
    """Detection engine run metadata and performance scores."""

    __tablename__ = "detection_runs"
    __table_args__ = (UniqueConstraint("name", name="uq_detection_runs_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    n_min_run: Mapped[int | None] = mapped_column(Integer, nullable=True)
    window: Mapped[str | None] = mapped_column(String(32), nullable=True)
    primary_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    baseline_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    episode_recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    row_recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    stores_monitored: Mapped[int | None] = mapped_column(Integer, nullable=True)
    flagged_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AlertORM(Base):
    """Individual phantom stock-out alert within a detection run."""

    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'resolved', 'false_positive')",
            name="ck_alerts_status",
        ),
        ForeignKeyConstraint(["run_id"], ["detection_runs.id"], ondelete="CASCADE"),
        Index("ix_alerts_run_risk", "run_id", "risk_score"),
        Index("ix_alerts_store_sku", "store_id", "sku_id"),
        Index("ix_alerts_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[str] = mapped_column(String(16), nullable=False)
    store_id: Mapped[str] = mapped_column(String(64), nullable=False)
    sku_id: Mapped[str] = mapped_column(String(64), nullable=False)
    on_hand: Mapped[float | None] = mapped_column(Float, nullable=True)
    units_sold: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_phantom: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
