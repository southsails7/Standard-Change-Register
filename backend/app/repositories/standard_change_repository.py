"""Data access for standard changes (the catalogue)."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import select

from app.models import StandardChange
from app.repositories.base import SqlAlchemyRepository


class StandardChangeRepository(Protocol):
    """Interface for catalogue data access."""

    def get(self, entity_id: int) -> StandardChange | None:
        """Return the entry with this ID, or None."""
        ...

    def add(self, entity: StandardChange) -> StandardChange:
        """Stage a new entry."""
        ...

    def list_active(self) -> list[StandardChange]:
        """Return active entries in code order (SC-001 first)."""
        ...


class SqlAlchemyStandardChangeRepository(SqlAlchemyRepository[StandardChange]):
    """``StandardChangeRepository`` backed by SQLAlchemy."""

    model = StandardChange

    def list_active(self) -> list[StandardChange]:
        """Active catalogue entries, in code order."""
        statement = (
            select(StandardChange)
            .where(StandardChange.is_active)
            .order_by(StandardChange.code)
        )
        return list(self._session.scalars(statement))
