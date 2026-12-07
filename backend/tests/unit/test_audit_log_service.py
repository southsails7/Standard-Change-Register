"""Unit tests for AuditLogService: UK date ranges, the CSV format, CSV
injection protection and the audit of the export itself."""

from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime, timezone

from app.auth.identity import AuthenticatedUser
from app.models import AuditLog, ChangeRequest, User
from app.models.enums import AuditAction, Role
from app.repositories.audit_repository import AuditLogFilters
from app.repositories.pagination import Page, PageRequest
from app.services.audit_log_service import AuditLogService, AuditSearch
from app.services.audit_service import AuditService
from tests.fakes import FakeAuditRepository, FakeUnitOfWork, FixedClock

EVE = AuthenticatedUser(3, "Eve W", "eve.w@example.test", Role.ADMIN)


class FakeReader:
    """Returns fixed rows and remembers the filters it was given."""

    def __init__(self, *rows: AuditLog) -> None:
        self.rows = list(rows)
        self.filters: AuditLogFilters | None = None

    def search(self, filters: AuditLogFilters, page: PageRequest) -> Page[AuditLog]:
        self.filters = filters
        return Page(self.rows, len(self.rows), page.page, page.page_size)

    def all_matching(self, filters: AuditLogFilters) -> list[AuditLog]:
        self.filters = filters
        return self.rows


def entry(**overrides: object) -> AuditLog:
    values: dict[str, object] = {
        "id": 1,
        "action": "CR_APPROVED",
        "details": '{"reference": "CR-0009"}',
        "created_at": datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc),
        "user": User(id=2, name="Bob W"),
        "change_request": ChangeRequest(id=9, reference="CR-0009"),
    }
    values.update(overrides)
    return AuditLog(**values)


def build(reader: FakeReader):
    audit_repo, uow = FakeAuditRepository(), FakeUnitOfWork()
    clock = FixedClock()
    service = AuditLogService(reader, AuditService(audit_repo, clock), uow, clock)
    return service, audit_repo, uow


def test_uk_dates_become_a_utc_range_in_winter() -> None:
    reader = FakeReader()
    service, _, _ = build(reader)

    service.search(
        AuditSearch(date_from=date(2026, 12, 1), date_to=date(2026, 12, 6)),
        PageRequest(),
    )

    assert reader.filters.start == datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    assert reader.filters.end == datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)


def test_uk_dates_allow_for_british_summer_time() -> None:
    reader = FakeReader()
    service, _, _ = build(reader)

    service.search(AuditSearch(date_from=date(2026, 7, 1)), PageRequest())

    # Midnight BST on 1 July is 23:00 UTC on 30 June.
    assert reader.filters.start == datetime(2026, 6, 30, 23, 0, tzinfo=timezone.utc)
    assert reader.filters.end is None


def test_text_and_action_are_passed_through() -> None:
    reader = FakeReader()
    service, _, _ = build(reader)

    service.search(AuditSearch(q="bob", action=AuditAction.LOGOUT), PageRequest())

    assert (reader.filters.q, reader.filters.action) == ("bob", AuditAction.LOGOUT)


def test_csv_export_has_a_header_and_one_row_per_entry() -> None:
    service, _, _ = build(FakeReader(entry(), entry(id=2, change_request=None)))

    export = service.export_csv(EVE, AuditSearch())

    rows = list(csv.reader(io.StringIO(export.content)))
    assert rows[0] == ["time_utc", "user", "action", "change_request", "details"]
    assert rows[1] == [
        "2026-12-06T10:00:00+00:00",
        "Bob W",
        "CR_APPROVED",
        "CR-0009",
        '{"reference": "CR-0009"}',
    ]
    assert rows[2][3] == ""
    assert export.rows == 2
    assert export.filename == "audit-log-2026-12-07.csv"


def test_csv_export_neutralises_spreadsheet_formulas() -> None:
    hostile = entry(user=User(id=9, name='=HYPERLINK("http://x")'))
    service, _, _ = build(FakeReader(hostile))

    rows = list(csv.reader(io.StringIO(service.export_csv(EVE, AuditSearch()).content)))

    assert rows[1][1] == '\'=HYPERLINK("http://x")'


def test_the_export_itself_is_audited() -> None:
    service, audit_repo, uow = build(FakeReader(entry()))

    service.export_csv(EVE, AuditSearch(action=AuditAction.CR_APPROVED))

    (row,) = audit_repo.entries
    assert row.action == "AUDIT_EXPORTED"
    assert row.user_id == EVE.id
    assert json.loads(row.details) == {"rows": 1, "action": "CR_APPROVED"}
    assert uow.commits == 1
