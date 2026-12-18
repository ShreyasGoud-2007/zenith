"""Plain domain entities and enumerations (storage-agnostic)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from app.domain.scope import Role


class SourceKind(StrEnum):
    """Origin of every database row (`RULES.md` §3 / Prompt 3 T2)."""

    SYNTHETIC = "synthetic"
    REAL = "real"


class AccessRequestStatus(StrEnum):
    """Lifecycle states for an uninvited access request."""

    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


class CandidateType(StrEnum):
    """Diagnostic classification of a flagged SKU-store-day."""

    PHANTOM = "phantom"
    MISPLACED = "misplaced"
    DELISTED_OR_RANGE = "delisted_or_range"
    DEMAND_DROP = "demand_drop"
    DATA_GAP = "data_gap"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class CandidateScopeFlag(StrEnum):
    """Routing classification produced by the systemic router (I1)."""

    STORE_LOCAL = "store_local"
    SYSTEMIC = "systemic"


class VerdictReasonCode(StrEnum):
    """Enumerated manager verification outcomes (`README.md` §4.4)."""

    FOUND_PHANTOM = "found_phantom"
    SHELF_FINE = "shelf_fine"
    MISPLACED = "misplaced"
    DELISTED = "delisted"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class User:
    """Registered application user."""

    user_id: str
    username: str
    password_hash: str
    role: Role
    is_active: bool
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class Invite:
    """Single-use invite bound to a role and store scope (code stored hashed)."""

    invite_id: str
    code_hash: str
    role: Role
    store_ids: tuple[str, ...]
    expires_at: datetime
    used_at: datetime | None
    created_by: str
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class AccessRequest:
    """Pending or resolved request for access without an invite code."""

    request_id: str
    username: str
    note: str
    status: AccessRequestStatus
    assigned_role: Role | None
    assigned_store_ids: tuple[str, ...]
    reviewed_by: str | None
    reviewed_at: datetime | None
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class Store:
    """Retail store metadata."""

    store_id: str
    name: str
    store_format: str
    region: str
    timezone: str
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class Sku:
    """Product SKU metadata."""

    sku_id: str
    name: str
    category: str | None
    unit_price: float | None
    unit_margin: float | None
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class Candidate:
    """Ranked daily candidate item for a store."""

    candidate_id: str
    candidate_date: date
    store_id: str
    sku_id: str
    score: float
    candidate_type: CandidateType
    reason: str
    evidence: dict[str, Any]
    onset_earliest: date | None
    onset_most_likely: date | None
    cause_hypotheses: list[dict[str, Any]]
    scope_flag: CandidateScopeFlag
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class Verdict:
    """Append-only manager verification verdict for a store-SKU-day."""

    verdict_id: str
    verdict_date: date
    store_id: str
    sku_id: str
    user_id: str
    user_role: Role
    reason_code: VerdictReasonCode
    idempotency_key: str
    notes: str | None
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class StockAdjustment:
    """Inventory correction written after a confirmed phantom verdict."""

    adjustment_id: str
    verdict_id: str
    adjustment_date: date
    store_id: str
    sku_id: str
    previous_on_hand: float
    new_on_hand: float
    is_reverted: bool
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class AuditEntry:
    """Append-only hash-chained audit log record."""

    audit_id: str
    seq: int
    actor_user_id: str | None
    action: str
    target_type: str
    target_id: str
    details: dict[str, Any]
    prev_hash: str
    entry_hash: str
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class SystemicIssue:
    """Chain-wide systemic issue routed to the HQ queue."""

    issue_id: str
    issue_date: date
    sku_id: str
    affected_store_ids: tuple[str, ...]
    affected_store_count: int
    onset_date: date | None
    estimated_lost_units: float
    summary: str
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class DetectabilityRecord:
    """Per-SKU-store detectability and blind-spot coverage record (P3)."""

    record_id: str
    store_id: str
    sku_id: str
    expected_daily_demand: float
    days_to_detect: int | None
    is_blind_spot: bool
    cycle_count_cadence_days: int | None
    source: SourceKind
    updated_at: datetime


@dataclass(frozen=True)
class ReorderSuggestion:
    """Suggested replenishment quantity generated on fix closure (P4)."""

    suggestion_id: str
    verdict_id: str
    suggestion_date: date
    store_id: str
    sku_id: str
    expected_daily_demand: float
    lead_time_days: int
    suggested_qty: float
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class RecoveryTracking:
    """Post-fix sales recovery measurement against expected demand (P4)."""

    tracking_id: str
    verdict_id: str
    store_id: str
    sku_id: str
    fix_date: date
    window_days: int
    observed_units: float
    expected_units: float
    recovery_ratio: float | None
    source: SourceKind
    updated_at: datetime


@dataclass(frozen=True)
class StoreHealthWeekly:
    """Weekly store health digest aggregate (P5)."""

    health_id: str
    week_start: date
    store_id: str
    phantom_rate_estimate: float
    phantom_rate_ci_low: float
    phantom_rate_ci_high: float
    trend_delta: float
    cause_mix: dict[str, float]
    blind_spot_count: int
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class ChartSeriesPoint:
    """Precomputed daily sales-vs-stock point for candidate detail charts."""

    point_id: str
    series_date: date
    store_id: str
    sku_id: str
    units_sold: float | None
    on_hand: float | None
    on_promo: bool
    suspicion_score: float | None
    source: SourceKind


@dataclass(frozen=True)
class FilterState:
    """Saved incremental hidden-state filter values per store-SKU."""

    store_id: str
    sku_id: str
    last_date: date
    posterior_phantom: float
    expected_demand: float
    silent_days: int
    state_payload: dict[str, Any]
    source: SourceKind
    updated_at: datetime


@dataclass(frozen=True)
class ConfigVersion:
    """Versioned engine/app configuration snapshot."""

    config_id: str
    version: int
    payload: dict[str, Any]
    created_by: str
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class IngestRun:
    """Audit record for a raw data ingest execution."""

    run_id: str
    adapter_name: str
    file_sha256: str
    rows_in: int
    rows_out: int
    rows_quarantined: int
    status: str
    report_path: str
    source: SourceKind
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True)
class QuarantineRow:
    """Invalid or anomalous input row quarantined during ingest."""

    quarantine_id: str
    run_id: str
    row_number: int
    reason: str
    raw_payload: dict[str, Any]
    source: SourceKind
    created_at: datetime


@dataclass(frozen=True)
class SessionRecord:
    """Opaque server-side session record (stores only hashed session id)."""

    session_hash: str
    user_id: str
    expires_at: datetime
    idle_expires_at: datetime
    revoked_at: datetime | None
    source: SourceKind
    created_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)
