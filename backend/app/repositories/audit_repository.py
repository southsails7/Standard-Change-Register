"""Data access for the audit log (insert-only)."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy.orm import Session

from app.models import AuditLog
from app.repositories.base import SessionProvider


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
