"""Viewing and exporting the audit log (US9; CSV export is a Could).

Reading goes through ``AuditLogReader`` and writing through ``AuditService``,
so this service can record that an export happened but can never change an
existing row (the database triggers would refuse that anyway).
"""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from app.auth.identity import AuthenticatedUser
from app.clock import LONDON, Clock
from app.models import AuditLog
from app.models.enums import AuditAction
from app.repositories.audit_repository import AuditLogFilters, AuditLogReader
from app.repositories.base import UnitOfWork
from app.repositories.pagination import Page, PageRequest
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

CSV_COLUMNS = ("time_utc", "user", "action", "change_request", "details")
#: A cell starting with one of these could run as a formula in a spreadsheet
#: (CSV injection), so it is prefixed with an apostrophe.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class AuditSearch:
    """What the admin asked for: free text, an action and a UK date range."""

    q: str | None = None
    action: AuditAction | None = None
    date_from: date | None = None
    date_to: date | None = None


@dataclass(frozen=True)
class CsvExport:
    """A finished export: the file name and its contents."""

    filename: str
    content: str
    rows: int


class AuditLogService:
    """Searches the audit log and exports it as CSV."""

    def __init__(
        self,
        reader: AuditLogReader,
        audit: AuditService,
        unit_of_work: UnitOfWork,
        clock: Clock,
    ) -> None:
        self._reader = reader
        self._audit = audit
        self._uow = unit_of_work
        self._clock = clock

    def search(self, search: AuditSearch, page: PageRequest) -> Page[AuditLog]:
        """One page of matching entries, newest first."""
        return self._reader.search(self._filters(search), page)

    def export_csv(self, actor: AuthenticatedUser, search: AuditSearch) -> CsvExport:
        """Every matching entry as CSV. The export itself is audited
        (``AUDIT_EXPORTED``), so there is a record of who took a copy."""
        entries = self._reader.all_matching(self._filters(search))
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(CSV_COLUMNS)
        for entry in entries:
            writer.writerow([_safe_cell(value) for value in _csv_row(entry)])
        self._audit.record(
            AuditAction.AUDIT_EXPORTED,
            actor.id,
            details={"rows": len(entries), **_describe(search)},
        )
        self._uow.commit()
        logger.info("User %s exported %s audit rows", actor.id, len(entries))
        return CsvExport(
            filename=f"audit-log-{self._clock.today().isoformat()}.csv",
            content=buffer.getvalue(),
            rows=len(entries),
        )

    @staticmethod
    def _filters(search: AuditSearch) -> AuditLogFilters:
        """Turn UK calendar dates into a UTC range: from the start of
        ``date_from`` up to (not including) the day after ``date_to``."""
        return AuditLogFilters(
            q=search.q or None,
            action=search.action,
            start=_start_of_uk_day(search.date_from) if search.date_from else None,
            end=(
                _start_of_uk_day(search.date_to + timedelta(days=1))
                if search.date_to
                else None
            ),
        )


def _start_of_uk_day(day: date) -> datetime:
    """Midnight in London on ``day``, as a UTC instant (handles BST)."""
    return datetime.combine(day, time.min, tzinfo=LONDON).astimezone(timezone.utc)


def _csv_row(entry: AuditLog) -> list[str]:
    """One CSV row for an audit entry."""
    return [
        entry.created_at.astimezone(timezone.utc).isoformat(),
        entry.user.name,
        entry.action,
        entry.change_request.reference if entry.change_request else "",
        entry.details or "",
    ]


def _safe_cell(value: str) -> str:
    """Neutralise values a spreadsheet would treat as formulas."""
    return f"'{value}" if value.startswith(FORMULA_STARTS) else value


def _describe(search: AuditSearch) -> dict[str, str]:
    """The filters used, for the export's own audit row."""
    described = {
        "q": search.q,
        "action": search.action.value if search.action else None,
        "from": search.date_from.isoformat() if search.date_from else None,
        "to": search.date_to.isoformat() if search.date_to else None,
    }
    return {key: value for key, value in described.items() if value}
