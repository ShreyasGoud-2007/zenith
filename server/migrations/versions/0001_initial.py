"""Initial application database schema (SQLite and PostgreSQL compatible).

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-17 00:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SOURCE_CHECK = "source IN ('synthetic', 'real')"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("username", sa.String(length=128), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_users_source"),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("username"),
    )
    op.create_table(
        "stores",
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("store_format", sa.String(length=64), nullable=False),
        sa.Column("region", sa.String(length=64), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_stores_source"),
        sa.PrimaryKeyConstraint("store_id"),
    )
    op.create_table(
        "user_store_access",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_user_store_access_source"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "store_id"),
    )
    op.create_table(
        "skus",
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=128), nullable=True),
        sa.Column("unit_price", sa.Float(), nullable=True),
        sa.Column("unit_margin", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_skus_source"),
        sa.PrimaryKeyConstraint("sku_id"),
    )
    op.create_table(
        "invites",
        sa.Column("invite_id", sa.String(length=64), nullable=False),
        sa.Column("code_hash", sa.String(length=128), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("store_scope_json", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_used", sa.Boolean(), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_invites_source"),
        sa.ForeignKeyConstraint(["created_by"], ["users.user_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("invite_id"),
        sa.UniqueConstraint("code_hash"),
    )
    op.create_table(
        "access_requests",
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("username", sa.String(length=128), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("assigned_role", sa.String(length=32), nullable=True),
        sa.Column("assigned_store_scope_json", sa.JSON(), nullable=False),
        sa.Column("reviewed_by", sa.String(length=64), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'denied')",
            name="ck_access_requests_status",
        ),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_access_requests_source"),
        sa.PrimaryKeyConstraint("request_id"),
    )
    op.create_table(
        "candidates",
        sa.Column("candidate_id", sa.String(length=64), nullable=False),
        sa.Column("candidate_date", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("candidate_type", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("onset_earliest", sa.Date(), nullable=True),
        sa.Column("onset_most_likely", sa.Date(), nullable=True),
        sa.Column("cause_hypotheses_json", sa.JSON(), nullable=False),
        sa.Column("scope_flag", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "scope_flag IN ('store_local', 'systemic')",
            name="ck_candidates_scope_flag",
        ),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_candidates_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("candidate_id"),
        sa.UniqueConstraint(
            "candidate_date",
            "store_id",
            "sku_id",
            name="uq_candidates_day_store_sku",
        ),
    )
    op.create_index("ix_candidates_store_date", "candidates", ["store_id", "candidate_date"])

    op.create_table(
        "systemic_issues",
        sa.Column("issue_id", sa.String(length=64), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("affected_store_ids_json", sa.JSON(), nullable=False),
        sa.Column("affected_store_count", sa.Integer(), nullable=False),
        sa.Column("onset_date", sa.Date(), nullable=True),
        sa.Column("estimated_lost_units", sa.Float(), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_systemic_issues_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("issue_id"),
        sa.UniqueConstraint("issue_date", "sku_id", name="uq_systemic_day_sku"),
    )
    op.create_table(
        "detectability",
        sa.Column("record_id", sa.String(length=64), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("expected_daily_demand", sa.Float(), nullable=False),
        sa.Column("days_to_detect", sa.Integer(), nullable=True),
        sa.Column("is_blind_spot", sa.Boolean(), nullable=False),
        sa.Column("cycle_count_cadence_days", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_detectability_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("record_id"),
        sa.UniqueConstraint("store_id", "sku_id", name="uq_detectability_store_sku"),
    )
    op.create_index("ix_detectability_store", "detectability", ["store_id"])

    op.create_table(
        "verdicts",
        sa.Column("verdict_id", sa.String(length=64), nullable=False),
        sa.Column("verdict_date", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("user_role", sa.String(length=32), nullable=False),
        sa.Column("reason_code", sa.String(length=32), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reason_code IN ('found_phantom', 'shelf_fine', 'misplaced', 'delisted', 'skipped')",
            name="ck_verdicts_reason_code",
        ),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_verdicts_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("verdict_id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_verdicts_store_date", "verdicts", ["store_id", "verdict_date"])

    op.create_table(
        "stock_adjustments",
        sa.Column("adjustment_id", sa.String(length=64), nullable=False),
        sa.Column("verdict_id", sa.String(length=64), nullable=False),
        sa.Column("adjustment_date", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("previous_on_hand", sa.Float(), nullable=False),
        sa.Column("new_on_hand", sa.Float(), nullable=False),
        sa.Column("is_reverted", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_stock_adjustments_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verdict_id"], ["verdicts.verdict_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("adjustment_id"),
    )
    op.create_index("ix_stock_adjustments_store", "stock_adjustments", ["store_id"])

    op.create_table(
        "reorder_suggestions",
        sa.Column("suggestion_id", sa.String(length=64), nullable=False),
        sa.Column("verdict_id", sa.String(length=64), nullable=False),
        sa.Column("suggestion_date", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("expected_daily_demand", sa.Float(), nullable=False),
        sa.Column("lead_time_days", sa.Integer(), nullable=False),
        sa.Column("suggested_qty", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_reorder_suggestions_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verdict_id"], ["verdicts.verdict_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("suggestion_id"),
    )
    op.create_index("ix_reorder_suggestions_store", "reorder_suggestions", ["store_id"])

    op.create_table(
        "recovery_tracking",
        sa.Column("tracking_id", sa.String(length=64), nullable=False),
        sa.Column("verdict_id", sa.String(length=64), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("fix_date", sa.Date(), nullable=False),
        sa.Column("window_days", sa.Integer(), nullable=False),
        sa.Column("observed_units", sa.Float(), nullable=False),
        sa.Column("expected_units", sa.Float(), nullable=False),
        sa.Column("recovery_ratio", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_recovery_tracking_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verdict_id"], ["verdicts.verdict_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("tracking_id"),
    )
    op.create_index("ix_recovery_tracking_store", "recovery_tracking", ["store_id"])

    op.create_table(
        "store_health_weekly",
        sa.Column("health_id", sa.String(length=64), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("phantom_rate_estimate", sa.Float(), nullable=False),
        sa.Column("phantom_rate_ci_low", sa.Float(), nullable=False),
        sa.Column("phantom_rate_ci_high", sa.Float(), nullable=False),
        sa.Column("trend_delta", sa.Float(), nullable=False),
        sa.Column("cause_mix_json", sa.JSON(), nullable=False),
        sa.Column("blind_spot_count", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_store_health_weekly_source"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("health_id"),
        sa.UniqueConstraint("week_start", "store_id", name="uq_store_health_week_store"),
    )
    op.create_index("ix_store_health_weekly_store", "store_health_weekly", ["store_id"])

    op.create_table(
        "chart_series",
        sa.Column("point_id", sa.String(length=64), nullable=False),
        sa.Column("series_date", sa.Date(), nullable=False),
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("units_sold", sa.Float(), nullable=True),
        sa.Column("on_hand", sa.Float(), nullable=True),
        sa.Column("on_promo", sa.Boolean(), nullable=False),
        sa.Column("suspicion_score", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_chart_series_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("point_id"),
        sa.UniqueConstraint(
            "series_date",
            "store_id",
            "sku_id",
            name="uq_chart_series_day_store_sku",
        ),
    )
    op.create_index("ix_chart_series_store_sku", "chart_series", ["store_id", "sku_id"])

    op.create_table(
        "filter_state",
        sa.Column("store_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.String(length=64), nullable=False),
        sa.Column("last_date", sa.Date(), nullable=False),
        sa.Column("posterior_phantom", sa.Float(), nullable=False),
        sa.Column("expected_demand", sa.Float(), nullable=False),
        sa.Column("silent_days", sa.Integer(), nullable=False),
        sa.Column("state_payload_json", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_filter_state_source"),
        sa.ForeignKeyConstraint(["sku_id"], ["skus.sku_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.store_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("store_id", "sku_id"),
    )
    op.create_index("ix_filter_state_store", "filter_state", ["store_id"])

    op.create_table(
        "config_versions",
        sa.Column("config_id", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_config_versions_source"),
        sa.PrimaryKeyConstraint("config_id"),
        sa.UniqueConstraint("version"),
    )
    op.create_table(
        "audit_log",
        sa.Column("audit_id", sa.String(length=64), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("actor_user_id", sa.String(length=64), nullable=True),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("prev_hash", sa.String(length=128), nullable=False),
        sa.Column("entry_hash", sa.String(length=128), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_audit_log_source"),
        sa.PrimaryKeyConstraint("audit_id"),
        sa.UniqueConstraint("entry_hash"),
        sa.UniqueConstraint("seq"),
    )
    op.create_table(
        "ingest_runs",
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("adapter_name", sa.String(length=64), nullable=False),
        sa.Column("file_sha256", sa.String(length=128), nullable=False),
        sa.Column("rows_in", sa.Integer(), nullable=False),
        sa.Column("rows_out", sa.Integer(), nullable=False),
        sa.Column("rows_quarantined", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("report_path", sa.String(length=500), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_ingest_runs_source"),
        sa.PrimaryKeyConstraint("run_id"),
    )
    op.create_table(
        "quarantine_rows",
        sa.Column("quarantine_id", sa.String(length=64), nullable=False),
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("raw_payload_json", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_quarantine_rows_source"),
        sa.ForeignKeyConstraint(["run_id"], ["ingest_runs.run_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("quarantine_id"),
    )
    op.create_index("ix_quarantine_rows_run_id", "quarantine_rows", ["run_id"])

    op.create_table(
        "sessions",
        sa.Column("session_hash", sa.String(length=128), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("idle_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(SOURCE_CHECK, name="ck_sessions_source"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("session_hash"),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_sessions_user_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_index("ix_quarantine_rows_run_id", table_name="quarantine_rows")
    op.drop_table("quarantine_rows")
    op.drop_table("ingest_runs")
    op.drop_table("audit_log")
    op.drop_table("config_versions")
    op.drop_index("ix_filter_state_store", table_name="filter_state")
    op.drop_table("filter_state")
    op.drop_index("ix_chart_series_store_sku", table_name="chart_series")
    op.drop_table("chart_series")
    op.drop_index("ix_store_health_weekly_store", table_name="store_health_weekly")
    op.drop_table("store_health_weekly")
    op.drop_index("ix_recovery_tracking_store", table_name="recovery_tracking")
    op.drop_table("recovery_tracking")
    op.drop_index("ix_reorder_suggestions_store", table_name="reorder_suggestions")
    op.drop_table("reorder_suggestions")
    op.drop_index("ix_stock_adjustments_store", table_name="stock_adjustments")
    op.drop_table("stock_adjustments")
    op.drop_index("ix_verdicts_store_date", table_name="verdicts")
    op.drop_table("verdicts")
    op.drop_index("ix_detectability_store", table_name="detectability")
    op.drop_table("detectability")
    op.drop_table("systemic_issues")
    op.drop_index("ix_candidates_store_date", table_name="candidates")
    op.drop_table("candidates")
    op.drop_table("access_requests")
    op.drop_table("invites")
    op.drop_table("skus")
    op.drop_table("user_store_access")
    op.drop_table("stores")
    op.drop_table("users")
