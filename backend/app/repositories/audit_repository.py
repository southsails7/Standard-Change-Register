"""Data access for the audit log: insert-only writing, and read-only searching."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, contains_eager

from app.models import AuditLog, ChangeRequest, User
from app.models.enums import AuditAction
from app.repositories.base import SessionProvider
from app.repositories.pagination import Page, PageRequest, escape_like, paginate


class AuditRepository(Protocol):
    """Interface the audit service depends on. There is deliberately no
    update or delete method: audit rows can only be added."""

    def add(self, entry: AuditLog) -> AuditLog:
        """Stage a new audit row."""
        ...


class SqlAlchemyAuditRepository:
    """``AuditRepository`` backed by SQLAlchemy.

    It does not extend ``SqlAlchemyRepository``, so it inherits no general
    methods: insert is the only operation offered.
    """

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    @property
    def _session(self) -> Session:
        """The session for the current request."""
        return self._session_provider()

    def add(self, entry: AuditLog) -> AuditLog:
        """Stage the audit row (saved when the caller commits)."""
        self._session.add(entry)
        self._session.flush()
        return entry


@dataclass(frozen=True)
class AuditLogFilters:
    """Conditions for the audit log screen, combined with AND (US9).

    ``start`` and ``end`` are UTC instants; ``end`` is exclusive. The service
    converts the screen's UK dates into these.
    """

    q: str | None = None
    action: AuditAction | None = None
    start: datetime | None = None
    end: datetime | None = None


class AuditLogReader(Protocol):
    """Read-only access to the audit log, kept apart from ``AuditRepository``
    (interface segregation): the writer cannot read, the reader cannot write."""

    def search(self, filters: AuditLogFilters, page: PageRequest) -> Page[AuditLog]:
        """One page of matching rows, newest first."""
        ...

    def all_matching(self, filters: AuditLogFilters) -> list[AuditLog]:
        """Every matching row, newest first (for the CSV export)."""
        ...


class SqlAlchemyAuditLogReader:
    """``AuditLogReader`` backed by SQLAlchemy."""

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    @property
    def _session(self) -> Session:
        """The session for the current request."""
        return self._session_provider()

    def search(self, filters: AuditLogFilters, page: PageRequest) -> Page[AuditLog]:
        """Newest first, with the user and change request loaded."""
        return paginate(self._session, self._statement(filters), page)

    def all_matching(self, filters: AuditLogFilters) -> list[AuditLog]:
        """Every matching row, newest first."""
        return list(self._session.scalars(self._statement(filters)))

    @staticmethod
    def _statement(filters: AuditLogFilters) -> Select[tuple[AuditLog]]:
        """The free text matches the action, the details, the user's name or
        the change request's reference, ignoring case."""
        statement = (
            select(AuditLog)
            .join(AuditLog.user)
            .outerjoin(AuditLog.change_request)
            .options(
                contains_eager(AuditLog.user),
                contains_eager(AuditLog.change_request),
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        )
        if filters.q:
            pattern = f"%{escape_like(filters.q.lower())}%"
            statement = statement.where(
                or_(
                    *(
                        func.lower(column).like(pattern, escape="\\")
                        for column in (
                            AuditLog.action,
                            AuditLog.details,
                            User.name,
                            ChangeRequest.reference,
                        )
                    )
                )
            )
        if filters.action is not None:
            statement = statement.where(AuditLog.action == filters.action.value)
        if filters.start is not None:
            statement = statement.where(AuditLog.created_at >= filters.start)
        if filters.end is not None:
            statement = statement.where(AuditLog.created_at < filters.end)
        return statement
