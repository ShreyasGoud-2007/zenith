"""SQLAlchemy 2 repository adapters (compatible with SQLite and PostgreSQL)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Engine, create_engine, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.domain.models import (
    AccessRequest,
    AuditEntry,
    Candidate,
    CandidateScopeFlag,
    CandidateType,
    ChartSeriesPoint,
    ConfigVersion,
    DetectabilityRecord,
    FilterState,
    IngestRun,
    Invite,
    QuarantineRow,
    RecoveryTracking,
    ReorderSuggestion,
    SessionRecord,
    Sku,
    SourceKind,
    StockAdjustment,
    Store,
    StoreHealthWeekly,
    SystemicIssue,
    User,
    Verdict,
    VerdictReasonCode,
)
from app.domain.scope import Role, Scope
from app.repositories.base import ScopeError
from app.repositories.orm import (
    AccessRequestORM,
    AuditLogORM,
    CandidateORM,
    ChartSeriesORM,
    ConfigVersionORM,
    DetectabilityORM,
    FilterStateORM,
    IngestRunORM,
    InviteORM,
    QuarantineRowORM,
    RecoveryTrackingORM,
    ReorderSuggestionORM,
    SessionORM,
    SkuORM,
    StockAdjustmentORM,
    StoreHealthWeeklyORM,
    StoreORM,
    SystemicIssueORM,
    UserORM,
    UserStoreAccessORM,
    VerdictORM,
)


def create_db_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine for SQLite or PostgreSQL."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, future=True, connect_args=connect_args)


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    """Create a SQLAlchemy sessionmaker bound to `database_url`."""
    engine = create_db_engine(database_url)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def _as_utc(dt: datetime) -> datetime:
    """Ensure datetimes read from SQLite carry explicit UTC timezone info."""
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _as_utc_opt(dt: datetime | None) -> datetime | None:
    """Ensure optional datetimes read from SQLite carry explicit UTC timezone info."""
    return _as_utc(dt) if dt is not None else None


def _allowed_store_ids(scope: Scope, store_id: str | None = None) -> tuple[str, ...]:
    """Resolve effective store IDs allowed under `scope`, returning empty tuple if none."""
    if scope.is_empty():
        return ()
    if store_id is None:
        return tuple(sorted(scope.allowed_store_ids))
    return (store_id,) if scope.allows_store(store_id) else ()


def _to_store(row: StoreORM) -> Store:
    return Store(
        store_id=row.store_id,
        name=row.name,
        store_format=row.store_format,
        region=row.region,
        timezone=row.timezone,
        source=SourceKind(row.source),
        created_at=_as_utc(row.created_at),
    )


def _to_candidate(row: CandidateORM) -> Candidate:
    return Candidate(
        candidate_id=row.candidate_id,
        candidate_date=row.candidate_date,
        store_id=row.store_id,
        sku_id=row.sku_id,
        score=row.score,
        candidate_type=CandidateType(row.candidate_type),
        reason=row.reason,
        evidence=dict(row.evidence_json),
        onset_earliest=row.onset_earliest,
        onset_most_likely=row.onset_most_likely,
        cause_hypotheses=[dict(item) for item in row.cause_hypotheses_json],
        scope_flag=CandidateScopeFlag(row.scope_flag),
        source=SourceKind(row.source),
        created_at=_as_utc(row.created_at),
    )


def _to_verdict(row: VerdictORM) -> Verdict:
    return Verdict(
        verdict_id=row.verdict_id,
        verdict_date=row.verdict_date,
        store_id=row.store_id,
        sku_id=row.sku_id,
        user_id=row.user_id,
        user_role=Role(row.user_role),
        reason_code=VerdictReasonCode(row.reason_code),
        idempotency_key=row.idempotency_key,
        notes=row.notes,
        source=SourceKind(row.source),
        created_at=_as_utc(row.created_at),
    )


class SQLAlchemyStoreRepository:
    """Store-scoped repository enforcing `Scope` on every store query and write."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_stores(self, scope: Scope) -> list[Store]:
        """Return only stores present in `scope.allowed_store_ids`."""
        allowed = _allowed_store_ids(scope)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(StoreORM).where(StoreORM.store_id.in_(allowed)).order_by(StoreORM.store_id)
            )
            return [_to_store(row) for row in db.scalars(stmt).all()]

    def get_store(self, scope: Scope, store_id: str) -> Store | None:
        """Return a single store only if `store_id` is inside `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return None
        with self._session_factory() as db:
            stmt = select(StoreORM).where(StoreORM.store_id.in_(allowed))
            row = db.scalars(stmt).first()
            return _to_store(row) if row is not None else None

    def list_candidates(
        self,
        scope: Scope,
        *,
        candidate_date: date | None = None,
        store_id: str | None = None,
    ) -> list[Candidate]:
        """List ranked candidates filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = select(CandidateORM).where(CandidateORM.store_id.in_(allowed))
            if candidate_date is not None:
                stmt = stmt.where(CandidateORM.candidate_date == candidate_date)
            stmt = stmt.order_by(CandidateORM.score.desc(), CandidateORM.sku_id.asc())
            return [_to_candidate(row) for row in db.scalars(stmt).all()]

    def get_candidate(self, scope: Scope, candidate_id: str) -> Candidate | None:
        """Return a candidate only if its `store_id` is within `scope`."""
        allowed = _allowed_store_ids(scope)
        if not allowed:
            return None
        with self._session_factory() as db:
            stmt = select(CandidateORM).where(
                CandidateORM.candidate_id == candidate_id,
                CandidateORM.store_id.in_(allowed),
            )
            row = db.scalars(stmt).first()
            return _to_candidate(row) if row is not None else None

    def list_verdicts(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
        sku_id: str | None = None,
    ) -> list[Verdict]:
        """List verdicts filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = select(VerdictORM).where(VerdictORM.store_id.in_(allowed))
            if sku_id is not None:
                stmt = stmt.where(VerdictORM.sku_id == sku_id)
            stmt = stmt.order_by(VerdictORM.created_at.desc())
            return [_to_verdict(row) for row in db.scalars(stmt).all()]

    def append_verdict(self, scope: Scope, verdict: Verdict) -> Verdict:
        """Append a new immutable verdict if `verdict.store_id` is inside `scope`."""
        if not scope.allows_store(verdict.store_id):
            raise ScopeError("Cannot append verdict for a store outside Scope.")
        with self._session_factory() as db:
            row = VerdictORM(
                verdict_id=verdict.verdict_id,
                verdict_date=verdict.verdict_date,
                store_id=verdict.store_id,
                sku_id=verdict.sku_id,
                user_id=verdict.user_id,
                user_role=str(verdict.user_role),
                reason_code=str(verdict.reason_code),
                idempotency_key=verdict.idempotency_key,
                notes=verdict.notes,
                source=str(verdict.source),
                created_at=verdict.created_at,
            )
            db.add(row)
            db.commit()
            return verdict

    def list_stock_adjustments(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[StockAdjustment]:
        """List stock adjustments filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(StockAdjustmentORM)
                .where(StockAdjustmentORM.store_id.in_(allowed))
                .order_by(StockAdjustmentORM.created_at.desc())
            )
            return [
                StockAdjustment(
                    adjustment_id=r.adjustment_id,
                    verdict_id=r.verdict_id,
                    adjustment_date=r.adjustment_date,
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    previous_on_hand=r.previous_on_hand,
                    new_on_hand=r.new_on_hand,
                    is_reverted=r.is_reverted,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_detectability(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[DetectabilityRecord]:
        """List SKU-store detectability records filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(DetectabilityORM)
                .where(DetectabilityORM.store_id.in_(allowed))
                .order_by(DetectabilityORM.store_id, DetectabilityORM.sku_id)
            )
            return [
                DetectabilityRecord(
                    record_id=r.record_id,
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    expected_daily_demand=r.expected_daily_demand,
                    days_to_detect=r.days_to_detect,
                    is_blind_spot=r.is_blind_spot,
                    cycle_count_cadence_days=r.cycle_count_cadence_days,
                    source=SourceKind(r.source),
                    updated_at=_as_utc(r.updated_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_reorder_suggestions(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[ReorderSuggestion]:
        """List reorder suggestions filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(ReorderSuggestionORM)
                .where(ReorderSuggestionORM.store_id.in_(allowed))
                .order_by(ReorderSuggestionORM.created_at.desc())
            )
            return [
                ReorderSuggestion(
                    suggestion_id=r.suggestion_id,
                    verdict_id=r.verdict_id,
                    suggestion_date=r.suggestion_date,
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    expected_daily_demand=r.expected_daily_demand,
                    lead_time_days=r.lead_time_days,
                    suggested_qty=r.suggested_qty,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_recovery_tracking(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[RecoveryTracking]:
        """List post-fix recovery tracking filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(RecoveryTrackingORM)
                .where(RecoveryTrackingORM.store_id.in_(allowed))
                .order_by(RecoveryTrackingORM.fix_date.desc())
            )
            return [
                RecoveryTracking(
                    tracking_id=r.tracking_id,
                    verdict_id=r.verdict_id,
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    fix_date=r.fix_date,
                    window_days=r.window_days,
                    observed_units=r.observed_units,
                    expected_units=r.expected_units,
                    recovery_ratio=r.recovery_ratio,
                    source=SourceKind(r.source),
                    updated_at=_as_utc(r.updated_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_store_health_weekly(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[StoreHealthWeekly]:
        """List weekly store health summaries filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(StoreHealthWeeklyORM)
                .where(StoreHealthWeeklyORM.store_id.in_(allowed))
                .order_by(StoreHealthWeeklyORM.week_start.desc())
            )
            return [
                StoreHealthWeekly(
                    health_id=r.health_id,
                    week_start=r.week_start,
                    store_id=r.store_id,
                    phantom_rate_estimate=r.phantom_rate_estimate,
                    phantom_rate_ci_low=r.phantom_rate_ci_low,
                    phantom_rate_ci_high=r.phantom_rate_ci_high,
                    trend_delta=r.trend_delta,
                    cause_mix=dict(r.cause_mix_json),
                    blind_spot_count=r.blind_spot_count,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_chart_series(
        self,
        scope: Scope,
        *,
        store_id: str,
        sku_id: str,
    ) -> list[ChartSeriesPoint]:
        """List daily sales-vs-stock chart series only if `store_id` is in `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(ChartSeriesORM)
                .where(
                    ChartSeriesORM.store_id.in_(allowed),
                    ChartSeriesORM.sku_id == sku_id,
                )
                .order_by(ChartSeriesORM.series_date.asc())
            )
            return [
                ChartSeriesPoint(
                    point_id=r.point_id,
                    series_date=r.series_date,
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    units_sold=r.units_sold,
                    on_hand=r.on_hand,
                    on_promo=r.on_promo,
                    suspicion_score=r.suspicion_score,
                    source=SourceKind(r.source),
                )
                for r in db.scalars(stmt).all()
            ]

    def list_filter_states(
        self,
        scope: Scope,
        *,
        store_id: str | None = None,
    ) -> list[FilterState]:
        """List incremental filter states filtered strictly by `scope`."""
        allowed = _allowed_store_ids(scope, store_id)
        if not allowed:
            return []
        with self._session_factory() as db:
            stmt = (
                select(FilterStateORM)
                .where(FilterStateORM.store_id.in_(allowed))
                .order_by(FilterStateORM.store_id, FilterStateORM.sku_id)
            )
            return [
                FilterState(
                    store_id=r.store_id,
                    sku_id=r.sku_id,
                    last_date=r.last_date,
                    posterior_phantom=r.posterior_phantom,
                    expected_demand=r.expected_demand,
                    silent_days=r.silent_days,
                    state_payload=dict(r.state_payload_json),
                    source=SourceKind(r.source),
                    updated_at=_as_utc(r.updated_at),
                )
                for r in db.scalars(stmt).all()
            ]


class SQLAlchemyAuditRepository:
    """Append-only hash-chained audit repository (no update or delete path)."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def append_entry(self, entry: AuditEntry) -> AuditEntry:
        """Append a single immutable audit log entry."""
        with self._session_factory() as db:
            row = AuditLogORM(
                audit_id=entry.audit_id,
                seq=entry.seq,
                actor_user_id=entry.actor_user_id,
                action=entry.action,
                target_type=entry.target_type,
                target_id=entry.target_id,
                details_json=dict(entry.details),
                prev_hash=entry.prev_hash,
                entry_hash=entry.entry_hash,
                source=str(entry.source),
                created_at=entry.created_at,
            )
            db.add(row)
            db.commit()
            return entry

    def list_entries(self, *, limit: int = 100) -> list[AuditEntry]:
        """List audit log entries ordered by sequence ascending."""
        with self._session_factory() as db:
            stmt = select(AuditLogORM).order_by(AuditLogORM.seq.asc()).limit(limit)
            return [
                AuditEntry(
                    audit_id=r.audit_id,
                    seq=r.seq,
                    actor_user_id=r.actor_user_id,
                    action=r.action,
                    target_type=r.target_type,
                    target_id=r.target_id,
                    details=dict(r.details_json),
                    prev_hash=r.prev_hash,
                    entry_hash=r.entry_hash,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def get_latest_entry(self) -> AuditEntry | None:
        """Return the highest-sequence audit entry, or None if empty."""
        with self._session_factory() as db:
            stmt = select(AuditLogORM).order_by(AuditLogORM.seq.desc()).limit(1)
            row = db.scalars(stmt).first()
            if row is None:
                return None
            return AuditEntry(
                audit_id=row.audit_id,
                seq=row.seq,
                actor_user_id=row.actor_user_id,
                action=row.action,
                target_type=row.target_type,
                target_id=row.target_id,
                details=dict(row.details_json),
                prev_hash=row.prev_hash,
                entry_hash=row.entry_hash,
                source=SourceKind(row.source),
                created_at=_as_utc(row.created_at),
            )


class SQLAlchemyAuthRepository:
    """Authentication, session, invite, and access-request repository."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_user_by_id(self, user_id: str) -> User | None:
        """Fetch user by id."""
        with self._session_factory() as db:
            row = db.get(UserORM, user_id)
            return self._to_user(row) if row is not None else None

    def get_user_by_username(self, username: str) -> User | None:
        """Fetch user by username."""
        with self._session_factory() as db:
            row = db.scalars(select(UserORM).where(UserORM.username == username)).first()
            return self._to_user(row) if row is not None else None

    def get_user_store_ids(self, user_id: str) -> frozenset[str]:
        """Fetch permitted store ids assigned to `user_id`."""
        with self._session_factory() as db:
            stmt = select(UserStoreAccessORM.store_id).where(UserStoreAccessORM.user_id == user_id)
            return frozenset(db.scalars(stmt).all())

    def create_user(self, user: User, store_ids: tuple[str, ...]) -> User:
        """Persist a new user and their assigned store access rows."""
        with self._session_factory() as db:
            db.add(
                UserORM(
                    user_id=user.user_id,
                    username=user.username,
                    password_hash=user.password_hash,
                    role=str(user.role),
                    is_active=user.is_active,
                    source=str(user.source),
                    created_at=user.created_at,
                )
            )
            for sid in store_ids:
                db.add(
                    UserStoreAccessORM(
                        user_id=user.user_id,
                        store_id=sid,
                        source=str(user.source),
                        granted_at=user.created_at,
                    )
                )
            db.commit()
            return user

    def create_session(self, session: SessionRecord) -> SessionRecord:
        """Persist a hashed session record."""
        with self._session_factory() as db:
            db.add(
                SessionORM(
                    session_hash=session.session_hash,
                    user_id=session.user_id,
                    expires_at=session.expires_at,
                    idle_expires_at=session.idle_expires_at,
                    revoked_at=session.revoked_at,
                    metadata_json=dict(session.metadata),
                    source=str(session.source),
                    created_at=session.created_at,
                )
            )
            db.commit()
            return session

    def get_session_by_hash(self, session_hash: str) -> SessionRecord | None:
        """Look up a session by its SHA-256 hash."""
        with self._session_factory() as db:
            row = db.get(SessionORM, session_hash)
            if row is None:
                return None
            return SessionRecord(
                session_hash=row.session_hash,
                user_id=row.user_id,
                expires_at=_as_utc(row.expires_at),
                idle_expires_at=_as_utc(row.idle_expires_at),
                revoked_at=_as_utc_opt(row.revoked_at),
                source=SourceKind(row.source),
                created_at=_as_utc(row.created_at),
                metadata=dict(row.metadata_json),
            )

    def revoke_session(self, session_hash: str) -> None:
        """Revoke an existing session by hash."""
        with self._session_factory() as db:
            db.execute(
                update(SessionORM)
                .where(SessionORM.session_hash == session_hash)
                .values(revoked_at=datetime.now(UTC))
            )
            db.commit()

    def create_invite(self, invite: Invite) -> Invite:
        """Persist a single-use invite (code stored hashed)."""
        with self._session_factory() as db:
            db.add(
                InviteORM(
                    invite_id=invite.invite_id,
                    code_hash=invite.code_hash,
                    role=str(invite.role),
                    store_scope_json=list(invite.store_ids),
                    expires_at=invite.expires_at,
                    is_used=invite.used_at is not None,
                    used_at=invite.used_at,
                    created_by=invite.created_by,
                    source=str(invite.source),
                    created_at=invite.created_at,
                )
            )
            db.commit()
            return invite

    def get_invite_by_code_hash(self, code_hash: str) -> Invite | None:
        """Look up an invite by hashed invite code."""
        with self._session_factory() as db:
            row = db.scalars(select(InviteORM).where(InviteORM.code_hash == code_hash)).first()
            if row is None:
                return None
            return Invite(
                invite_id=row.invite_id,
                code_hash=row.code_hash,
                role=Role(row.role),
                store_ids=tuple(row.store_scope_json),
                expires_at=_as_utc(row.expires_at),
                used_at=_as_utc_opt(row.used_at),
                created_by=row.created_by,
                source=SourceKind(row.source),
                created_at=_as_utc(row.created_at),
            )

    def create_access_request(self, request: AccessRequest) -> AccessRequest:
        """Persist an uninvited access request in pending state."""
        with self._session_factory() as db:
            db.add(
                AccessRequestORM(
                    request_id=request.request_id,
                    username=request.username,
                    note=request.note,
                    status=str(request.status),
                    assigned_role=(
                        str(request.assigned_role) if request.assigned_role is not None else None
                    ),
                    assigned_store_scope_json=list(request.assigned_store_ids),
                    reviewed_by=request.reviewed_by,
                    reviewed_at=request.reviewed_at,
                    source=str(request.source),
                    created_at=request.created_at,
                )
            )
            db.commit()
            return request

    @staticmethod
    def _to_user(row: UserORM) -> User:
        return User(
            user_id=row.user_id,
            username=row.username,
            password_hash=row.password_hash,
            role=Role(row.role),
            is_active=row.is_active,
            source=SourceKind(row.source),
            created_at=_as_utc(row.created_at),
        )


class SQLAlchemySystemMetadataRepository:
    """Non-store-scoped catalog, systemic aggregate, config, and ingest metadata."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_skus(self) -> list[Sku]:
        """Return SKU catalog records."""
        with self._session_factory() as db:
            rows = db.scalars(select(SkuORM).order_by(SkuORM.sku_id)).all()
            return [
                Sku(
                    sku_id=r.sku_id,
                    name=r.name,
                    category=r.category,
                    unit_price=r.unit_price,
                    unit_margin=r.unit_margin,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in rows
            ]

    def list_systemic_issues(self, *, issue_date: date | None = None) -> list[SystemicIssue]:
        """Return chain-wide systemic HQ issues."""
        with self._session_factory() as db:
            stmt = select(SystemicIssueORM)
            if issue_date is not None:
                stmt = stmt.where(SystemicIssueORM.issue_date == issue_date)
            stmt = stmt.order_by(SystemicIssueORM.estimated_lost_units.desc())
            return [
                SystemicIssue(
                    issue_id=r.issue_id,
                    issue_date=r.issue_date,
                    sku_id=r.sku_id,
                    affected_store_ids=tuple(r.affected_store_ids_json),
                    affected_store_count=r.affected_store_count,
                    onset_date=r.onset_date,
                    estimated_lost_units=r.estimated_lost_units,
                    summary=r.summary,
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]

    def get_latest_config(self) -> ConfigVersion | None:
        """Return the latest versioned config snapshot, if any."""
        with self._session_factory() as db:
            row = db.scalars(
                select(ConfigVersionORM).order_by(ConfigVersionORM.version.desc()).limit(1)
            ).first()
            if row is None:
                return None
            return ConfigVersion(
                config_id=row.config_id,
                version=row.version,
                payload=dict(row.payload_json),
                created_by=row.created_by,
                source=SourceKind(row.source),
                created_at=_as_utc(row.created_at),
            )

    def list_ingest_runs(self, *, limit: int = 50) -> list[IngestRun]:
        """Return recent ingest run summaries."""
        with self._session_factory() as db:
            stmt = select(IngestRunORM).order_by(IngestRunORM.started_at.desc()).limit(limit)
            return [self._to_ingest_run(r) for r in db.scalars(stmt).all()]

    def get_completed_ingest_by_sha256(self, file_sha256: str) -> IngestRun | None:
        """Return an existing completed ingest run matching `file_sha256`, if any."""
        with self._session_factory() as db:
            stmt = (
                select(IngestRunORM)
                .where(
                    IngestRunORM.file_sha256 == file_sha256,
                    IngestRunORM.status.in_(("completed", "completed_override")),
                )
                .order_by(IngestRunORM.started_at.desc())
                .limit(1)
            )
            row = db.scalars(stmt).first()
            return self._to_ingest_run(row) if row is not None else None

    def record_ingest_run(
        self,
        run: IngestRun,
        quarantine_rows: list[QuarantineRow],
    ) -> IngestRun:
        """Persist an ingest run and its quarantined rows in one transaction."""
        with self._session_factory() as db:
            db.add(
                IngestRunORM(
                    run_id=run.run_id,
                    adapter_name=run.adapter_name,
                    file_sha256=run.file_sha256,
                    rows_in=run.rows_in,
                    rows_out=run.rows_out,
                    rows_quarantined=run.rows_quarantined,
                    status=run.status,
                    report_path=run.report_path,
                    source=str(run.source),
                    started_at=run.started_at,
                    finished_at=run.finished_at,
                )
            )
            for q in quarantine_rows:
                db.add(
                    QuarantineRowORM(
                        quarantine_id=q.quarantine_id,
                        run_id=q.run_id,
                        row_number=q.row_number,
                        reason=q.reason,
                        raw_payload_json=dict(q.raw_payload),
                        source=str(q.source),
                        created_at=q.created_at,
                    )
                )
            db.commit()
            return run

    def upsert_stores_and_skus(
        self,
        stores: list[Store],
        skus: list[Sku],
    ) -> None:
        """Insert or update store and SKU catalog rows idempotently."""
        with self._session_factory() as db:
            for st in stores:
                existing_store = db.get(StoreORM, st.store_id)
                if existing_store is None:
                    db.add(
                        StoreORM(
                            store_id=st.store_id,
                            name=st.name,
                            store_format=st.store_format,
                            region=st.region,
                            timezone=st.timezone,
                            source=str(st.source),
                            created_at=st.created_at,
                        )
                    )
                else:
                    existing_store.name = st.name
                    existing_store.store_format = st.store_format
                    existing_store.region = st.region
                    existing_store.timezone = st.timezone
                    existing_store.source = str(st.source)
            for sk in skus:
                existing_sku = db.get(SkuORM, sk.sku_id)
                if existing_sku is None:
                    db.add(
                        SkuORM(
                            sku_id=sk.sku_id,
                            name=sk.name,
                            category=sk.category,
                            unit_price=sk.unit_price,
                            unit_margin=sk.unit_margin,
                            source=str(sk.source),
                            created_at=sk.created_at,
                        )
                    )
                else:
                    existing_sku.name = sk.name
                    existing_sku.category = sk.category
                    existing_sku.unit_price = sk.unit_price
                    existing_sku.unit_margin = sk.unit_margin
                    existing_sku.source = str(sk.source)
            db.commit()

    def save_config_version(self, config: ConfigVersion) -> ConfigVersion:
        """Persist a config version if its version number does not yet exist."""
        with self._session_factory() as db:
            existing = db.scalars(
                select(ConfigVersionORM).where(ConfigVersionORM.version == config.version)
            ).first()
            if existing is None:
                db.add(
                    ConfigVersionORM(
                        config_id=config.config_id,
                        version=config.version,
                        payload_json=dict(config.payload),
                        created_by=config.created_by,
                        source=str(config.source),
                        created_at=config.created_at,
                    )
                )
                db.commit()
            return config

    @staticmethod
    def _to_ingest_run(r: IngestRunORM) -> IngestRun:
        return IngestRun(
            run_id=r.run_id,
            adapter_name=r.adapter_name,
            file_sha256=r.file_sha256,
            rows_in=r.rows_in,
            rows_out=r.rows_out,
            rows_quarantined=r.rows_quarantined,
            status=r.status,
            report_path=r.report_path,
            source=SourceKind(r.source),
            started_at=_as_utc(r.started_at),
            finished_at=_as_utc_opt(r.finished_at),
        )

    def list_quarantine_rows(self, run_id: str) -> list[QuarantineRow]:
        """Return quarantined rows for a given ingest run."""
        with self._session_factory() as db:
            stmt = (
                select(QuarantineRowORM)
                .where(QuarantineRowORM.run_id == run_id)
                .order_by(QuarantineRowORM.row_number.asc())
            )
            return [
                QuarantineRow(
                    quarantine_id=r.quarantine_id,
                    run_id=r.run_id,
                    row_number=r.row_number,
                    reason=r.reason,
                    raw_payload=dict(r.raw_payload_json),
                    source=SourceKind(r.source),
                    created_at=_as_utc(r.created_at),
                )
                for r in db.scalars(stmt).all()
            ]


class SQLAlchemyAlertsRepository:
    """Repository for detection_runs and alerts tables."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_detection_run(self, metadata: dict[str, Any]) -> int:
        """Insert a detection run record and return its id."""
        from app.repositories.orm import DetectionRunORM

        now = datetime.now(UTC)
        with self._session_factory() as db:
            row = DetectionRunORM(
                name=metadata["name"],
                n_min_run=metadata.get("n_min_run"),
                window=metadata.get("window"),
                primary_score=metadata.get("primary_score"),
                baseline_score=metadata.get("baseline_score"),
                episode_recall=metadata.get("episode_recall"),
                row_recall=metadata.get("row_recall"),
                stores_monitored=metadata.get("stores_monitored"),
                flagged_count=metadata.get("flagged_count"),
                created_at=now,
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            return int(row.id)

    def create_alerts_batch(self, run_id: int, alerts: list[dict[str, Any]]) -> int:
        """Insert a list of alert dicts atomically. Returns count inserted."""
        from app.repositories.orm import AlertORM

        now = datetime.now(UTC)
        with self._session_factory() as db:
            rows = [
                AlertORM(
                    run_id=run_id,
                    date=a["date"],
                    store_id=a["store_id"],
                    sku_id=a["sku_id"],
                    on_hand=a.get("on_hand"),
                    units_sold=a.get("units_sold"),
                    risk_score=float(a["risk_score"]),
                    is_phantom=a.get("is_phantom"),
                    reason=a.get("reason"),
                    status=a.get("status", "open"),
                    updated_at=now,
                )
                for a in alerts
            ]
            db.add_all(rows)
            db.commit()
            return len(rows)

    def get_detection_runs(self) -> list[Any]:
        """Return all detection runs ordered by created_at descending."""
        from app.repositories.orm import DetectionRunORM

        with self._session_factory() as db:
            stmt = select(DetectionRunORM).order_by(DetectionRunORM.created_at.desc())
            return list(db.scalars(stmt).all())

    def get_latest_run(self) -> Any | None:
        """Return the most recent detection run, or None."""
        from app.repositories.orm import DetectionRunORM

        with self._session_factory() as db:
            stmt = select(DetectionRunORM).order_by(DetectionRunORM.created_at.desc()).limit(1)
            return db.scalars(stmt).first()

    def get_run_by_id(self, run_id: int) -> Any | None:
        """Return a detection run by id, or None."""
        from app.repositories.orm import DetectionRunORM

        with self._session_factory() as db:
            return db.get(DetectionRunORM, run_id)

    def get_alerts(
        self,
        *,
        run_id: int | None = None,
        store_id: str | None = None,
        sku_id: str | None = None,
        status: str | None = None,
        min_risk: float | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Any], int]:
        """Return (page_rows, total_count) for alerts matching the given filters."""
        from sqlalchemy import func

        from app.repositories.orm import AlertORM

        with self._session_factory() as db:
            stmt = select(AlertORM)
            if run_id is not None:
                stmt = stmt.where(AlertORM.run_id == run_id)
            if store_id is not None:
                stmt = stmt.where(AlertORM.store_id == store_id)
            if sku_id is not None:
                stmt = stmt.where(AlertORM.sku_id == sku_id)
            if status is not None:
                stmt = stmt.where(AlertORM.status == status)
            if min_risk is not None:
                stmt = stmt.where(AlertORM.risk_score >= min_risk)

            count_stmt = select(func.count()).select_from(stmt.subquery())
            total: int = db.scalar(count_stmt) or 0

            page_stmt = stmt.order_by(AlertORM.risk_score.desc()).offset(offset).limit(limit)
            rows = list(db.scalars(page_stmt).all())
            return rows, total

    def get_alert_by_id(self, alert_id: int) -> Any | None:
        """Return an alert by id, or None."""
        from app.repositories.orm import AlertORM

        with self._session_factory() as db:
            return db.get(AlertORM, alert_id)

    def update_alert_status(self, alert_id: int, status: str) -> Any | None:
        """Update alert status and updated_at. Returns the updated row or None."""
        from app.repositories.orm import AlertORM

        with self._session_factory() as db:
            row = db.get(AlertORM, alert_id)
            if row is None:
                return None
            row.status = status
            row.updated_at = datetime.now(UTC)
            db.commit()
            db.refresh(row)
            return row
