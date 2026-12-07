"""Unit tests for AuditService."""

from __future__ import annotations

from datetime import datetime, timezone

from app.models.enums import AuditAction
from app.services.audit_service import AuditService
from tests.fakes import FakeAuditRepository, FixedClock


def test_record_stores_action_user_and_time() -> None:
    repo, clock = FakeAuditRepository(), FixedClock()

    entry = AuditService(repo, clock).record(AuditAction.LOGOUT, 7)

    assert repo.entries == [entry]
    assert entry.action == "LOGOUT"
    assert entry.user_id == 7
    assert entry.change_request_id is None
    assert entry.details is None
    assert entry.created_at == clock.now()


def test_record_serialises_details_as_sorted_json() -> None:
    repo = FakeAuditRepository()

    entry = AuditService(repo, FixedClock()).record(
        AuditAction.CR_AUTO_APPROVED,
        1,
        change_request_id=3,
        details={"standard_change": "SC-004", "a": 1},
    )

    assert entry.details == '{"a": 1, "standard_change": "SC-004"}'
    assert entry.change_request_id == 3


def test_record_accepts_an_explicit_time() -> None:
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)

    entry = AuditService(FakeAuditRepository(), FixedClock()).record(
        AuditAction.SC_CREATED, 1, at=when
    )

    assert entry.created_at == when


def test_record_logs_at_info(caplog) -> None:
    caplog.set_level("INFO")

    AuditService(FakeAuditRepository(), FixedClock()).record(AuditAction.LOGOUT, 7)

    assert "AUDIT LOGOUT user_id=7" in caplog.text
