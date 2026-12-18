"""Integration tests proving store-scope isolation and append-only verdicts/audit."""

from __future__ import annotations

import inspect
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.domain.models import AuditEntry, SourceKind, Verdict, VerdictReasonCode
from app.domain.scope import Role, Scope
from app.repositories.base import AuditRepository, ScopeError, StoreScopedRepository
from app.repositories.orm import (
    CandidateORM,
    ChartSeriesORM,
    DetectabilityORM,
    FilterStateORM,
    RecoveryTrackingORM,
    ReorderSuggestionORM,
    SkuORM,
    StockAdjustmentORM,
    StoreHealthWeeklyORM,
    StoreORM,
    UserORM,
    VerdictORM,
)
from app.repositories.sqlite import (
    SQLAlchemyAuditRepository,
    SQLAlchemyStoreRepository,
    create_session_factory,
)

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
DAY = date(2026, 12, 17)


def _run_migrations(db_path: Path) -> str:
    db_url = f"sqlite:///{db_path.as_posix()}"
    server_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(server_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(server_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")
    return db_url


def _seed_two_stores(db_url: str) -> None:
    session_factory = create_session_factory(db_url)
    with session_factory() as db:
        db.add(
            UserORM(
                user_id="U1",
                username="mgr_a",
                password_hash="argon2id$placeholder",
                role=Role.STORE_MANAGER,
                is_active=True,
                source=SourceKind.SYNTHETIC,
                created_at=NOW,
            )
        )
        db.add(
            SkuORM(
                sku_id="SKU_1",
                name="Whole Milk 1L",
                category="Dairy",
                unit_price=65.0,
                unit_margin=15.0,
                source=SourceKind.SYNTHETIC,
                created_at=NOW,
            )
        )
        for store_id, name in (("STORE_A", "Store Alpha"), ("STORE_B", "Store Beta")):
            db.add(
                StoreORM(
                    store_id=store_id,
                    name=name,
                    store_format="Urban",
                    region="South",
                    timezone="Asia/Kolkata",
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            db.add(
                CandidateORM(
                    candidate_id=f"CAND_{store_id}",
                    candidate_date=DAY,
                    store_id=store_id,
                    sku_id="SKU_1",
                    score=0.91 if store_id == "STORE_A" else 0.88,
                    candidate_type="phantom",
                    reason="6 silent days with 5 on hand",
                    evidence_json={"days_silent": 6},
                    onset_earliest=date(2026, 12, 11),
                    onset_most_likely=date(2026, 12, 12),
                    cause_hypotheses_json=[{"cause": "unexplained_loss_or_damage", "score": 0.7}],
                    scope_flag="store_local",
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            verdict_id = f"VERD_{store_id}"
            db.add(
                VerdictORM(
                    verdict_id=verdict_id,
                    verdict_date=DAY,
                    store_id=store_id,
                    sku_id="SKU_1",
                    user_id="U1",
                    user_role=Role.STORE_MANAGER,
                    reason_code=VerdictReasonCode.FOUND_PHANTOM,
                    idempotency_key=f"idem_{store_id}",
                    notes="shelf empty",
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            db.add(
                StockAdjustmentORM(
                    adjustment_id=f"ADJ_{store_id}",
                    verdict_id=verdict_id,
                    adjustment_date=DAY,
                    store_id=store_id,
                    sku_id="SKU_1",
                    previous_on_hand=5.0,
                    new_on_hand=0.0,
                    is_reverted=False,
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            db.add(
                DetectabilityORM(
                    record_id=f"DET_{store_id}",
                    store_id=store_id,
                    sku_id="SKU_1",
                    expected_daily_demand=3.2,
                    days_to_detect=4,
                    is_blind_spot=False,
                    cycle_count_cadence_days=None,
                    source=SourceKind.SYNTHETIC,
                    updated_at=NOW,
                )
            )
            db.add(
                ReorderSuggestionORM(
                    suggestion_id=f"REORD_{store_id}",
                    verdict_id=verdict_id,
                    suggestion_date=DAY,
                    store_id=store_id,
                    sku_id="SKU_1",
                    expected_daily_demand=3.2,
                    lead_time_days=3,
                    suggested_qty=10.0,
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            db.add(
                RecoveryTrackingORM(
                    tracking_id=f"REC_{store_id}",
                    verdict_id=verdict_id,
                    store_id=store_id,
                    sku_id="SKU_1",
                    fix_date=DAY,
                    window_days=7,
                    observed_units=20.0,
                    expected_units=22.4,
                    recovery_ratio=0.89,
                    source=SourceKind.SYNTHETIC,
                    updated_at=NOW,
                )
            )
            db.add(
                StoreHealthWeeklyORM(
                    health_id=f"HLTH_{store_id}",
                    week_start=date(2026, 12, 14),
                    store_id=store_id,
                    phantom_rate_estimate=0.03,
                    phantom_rate_ci_low=0.01,
                    phantom_rate_ci_high=0.05,
                    trend_delta=-0.01,
                    cause_mix_json={"unexplained_loss_or_damage": 1.0},
                    blind_spot_count=12,
                    source=SourceKind.SYNTHETIC,
                    created_at=NOW,
                )
            )
            db.add(
                ChartSeriesORM(
                    point_id=f"PT_{store_id}",
                    series_date=DAY,
                    store_id=store_id,
                    sku_id="SKU_1",
                    units_sold=0.0,
                    on_hand=5.0,
                    on_promo=False,
                    suspicion_score=0.91,
                    source=SourceKind.SYNTHETIC,
                )
            )
            db.add(
                FilterStateORM(
                    store_id=store_id,
                    sku_id="SKU_1",
                    last_date=DAY,
                    posterior_phantom=0.91,
                    expected_demand=3.2,
                    silent_days=6,
                    state_payload_json={"p": 0.91},
                    source=SourceKind.SYNTHETIC,
                    updated_at=NOW,
                )
            )
        db.commit()


def test_every_scoped_method_isolates_store_a_and_empty_scope(tmp_path: Path) -> None:
    """Every store-scoped repository method isolates Store A from Store B and empty Scope."""
    db_url = _run_migrations(tmp_path / "app.db")
    _seed_two_stores(db_url)
    repo = SQLAlchemyStoreRepository(create_session_factory(db_url))

    scope_a = Scope(user_id="U1", role=Role.STORE_MANAGER, allowed_store_ids=frozenset({"STORE_A"}))
    empty_scope = Scope(user_id="U1", role=Role.STORE_MANAGER, allowed_store_ids=frozenset())

    # 1. list_stores
    stores_a = repo.list_stores(scope_a)
    assert [s.store_id for s in stores_a] == ["STORE_A"]
    assert repo.list_stores(empty_scope) == []

    # 2. get_store
    assert repo.get_store(scope_a, "STORE_A") is not None
    assert repo.get_store(scope_a, "STORE_B") is None
    assert repo.get_store(empty_scope, "STORE_A") is None

    # 3. list_candidates
    cands_a = repo.list_candidates(scope_a, candidate_date=DAY)
    assert [c.store_id for c in cands_a] == ["STORE_A"]
    assert repo.list_candidates(scope_a, store_id="STORE_B") == []
    assert repo.list_candidates(empty_scope) == []

    # 4. get_candidate
    assert repo.get_candidate(scope_a, "CAND_STORE_A") is not None
    assert repo.get_candidate(scope_a, "CAND_STORE_B") is None
    assert repo.get_candidate(empty_scope, "CAND_STORE_A") is None

    # 5. list_verdicts
    verdicts_a = repo.list_verdicts(scope_a)
    assert [v.store_id for v in verdicts_a] == ["STORE_A"]
    assert repo.list_verdicts(scope_a, store_id="STORE_B") == []
    assert repo.list_verdicts(empty_scope) == []

    # 6. append_verdict
    new_verdict_b = Verdict(
        verdict_id="VERD_NEW_B",
        verdict_date=DAY,
        store_id="STORE_B",
        sku_id="SKU_1",
        user_id="U1",
        user_role=Role.STORE_MANAGER,
        reason_code=VerdictReasonCode.SHELF_FINE,
        idempotency_key="idem_new_b",
        notes=None,
        source=SourceKind.SYNTHETIC,
        created_at=NOW,
    )
    with pytest.raises(ScopeError):
        repo.append_verdict(scope_a, new_verdict_b)
    with pytest.raises(ScopeError):
        repo.append_verdict(
            empty_scope,
            Verdict(
                verdict_id="VERD_EMPTY",
                verdict_date=DAY,
                store_id="STORE_A",
                sku_id="SKU_1",
                user_id="U1",
                user_role=Role.STORE_MANAGER,
                reason_code=VerdictReasonCode.SHELF_FINE,
                idempotency_key="idem_empty",
                notes=None,
                source=SourceKind.SYNTHETIC,
                created_at=NOW,
            ),
        )
    repo.append_verdict(
        scope_a,
        Verdict(
            verdict_id="VERD_NEW_A",
            verdict_date=DAY,
            store_id="STORE_A",
            sku_id="SKU_1",
            user_id="U1",
            user_role=Role.STORE_MANAGER,
            reason_code=VerdictReasonCode.SHELF_FINE,
            idempotency_key="idem_new_a",
            notes=None,
            source=SourceKind.SYNTHETIC,
            created_at=NOW,
        ),
    )
    assert all(v.store_id == "STORE_A" for v in repo.list_verdicts(scope_a))

    # 7. list_stock_adjustments
    assert [x.store_id for x in repo.list_stock_adjustments(scope_a)] == ["STORE_A"]
    assert repo.list_stock_adjustments(scope_a, store_id="STORE_B") == []
    assert repo.list_stock_adjustments(empty_scope) == []

    # 8. list_detectability
    assert [x.store_id for x in repo.list_detectability(scope_a)] == ["STORE_A"]
    assert repo.list_detectability(scope_a, store_id="STORE_B") == []
    assert repo.list_detectability(empty_scope) == []

    # 9. list_reorder_suggestions
    assert [x.store_id for x in repo.list_reorder_suggestions(scope_a)] == ["STORE_A"]
    assert repo.list_reorder_suggestions(scope_a, store_id="STORE_B") == []
    assert repo.list_reorder_suggestions(empty_scope) == []

    # 10. list_recovery_tracking
    assert [x.store_id for x in repo.list_recovery_tracking(scope_a)] == ["STORE_A"]
    assert repo.list_recovery_tracking(scope_a, store_id="STORE_B") == []
    assert repo.list_recovery_tracking(empty_scope) == []

    # 11. list_store_health_weekly
    assert [x.store_id for x in repo.list_store_health_weekly(scope_a)] == ["STORE_A"]
    assert repo.list_store_health_weekly(scope_a, store_id="STORE_B") == []
    assert repo.list_store_health_weekly(empty_scope) == []

    # 12. list_chart_series
    assert [
        x.store_id for x in repo.list_chart_series(scope_a, store_id="STORE_A", sku_id="SKU_1")
    ] == ["STORE_A"]
    assert repo.list_chart_series(scope_a, store_id="STORE_B", sku_id="SKU_1") == []
    assert repo.list_chart_series(empty_scope, store_id="STORE_A", sku_id="SKU_1") == []

    # 13. list_filter_states
    assert [x.store_id for x in repo.list_filter_states(scope_a)] == ["STORE_A"]
    assert repo.list_filter_states(scope_a, store_id="STORE_B") == []
    assert repo.list_filter_states(empty_scope) == []

    # Ensure every public method on StoreScopedRepository requires a `scope` parameter
    for name, member in inspect.getmembers(StoreScopedRepository, predicate=inspect.isfunction):
        if name.startswith("_"):
            continue
        sig = inspect.signature(member)
        assert "scope" in sig.parameters, f"{name} is missing required 'scope' parameter"


def test_verdicts_and_audit_log_have_no_update_or_delete_path(tmp_path: Path) -> None:
    """Repositories expose no UPDATE or DELETE methods for verdicts or audit_log."""
    for cls in (
        StoreScopedRepository,
        SQLAlchemyStoreRepository,
        AuditRepository,
        SQLAlchemyAuditRepository,
    ):
        method_names = [m.lower() for m in dir(cls) if not m.startswith("_")]
        forbidden = [
            m
            for m in method_names
            if any(
                verb in m for verb in ("update", "delete", "remove", "truncate", "purge", "edit")
            )
        ]
        assert forbidden == [], f"Unexpected mutating methods on {cls.__name__}: {forbidden}"

    db_url = _run_migrations(tmp_path / "audit.db")
    audit_repo = SQLAlchemyAuditRepository(create_session_factory(db_url))
    entry = AuditEntry(
        audit_id="AUD_1",
        seq=1,
        actor_user_id="U1",
        action="test.created",
        target_type="store",
        target_id="STORE_A",
        details={"ok": True},
        prev_hash="0" * 64,
        entry_hash="a" * 64,
        source=SourceKind.SYNTHETIC,
        created_at=NOW,
    )
    audit_repo.append_entry(entry)
    assert audit_repo.get_latest_entry() == entry
    assert audit_repo.list_entries() == [entry]
