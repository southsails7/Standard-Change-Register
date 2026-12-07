"""Data access for standard changes (the catalogue)."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import Integer, cast, func, select

from app.models import StandardChange
from app.repositories.base import SqlAlchemyRepository
from app.services.references import STANDARD_CHANGE_PREFIX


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

    def list_all(self) -> list[StandardChange]:
        """Return every entry, active or not, in code order (admin)."""
        ...

    def highest_code_number(self) -> int:
        """Return the largest SC number used so far (0 if there are none)."""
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

    def list_all(self) -> list[StandardChange]:
        """Every entry, in code order."""
        statement = select(StandardChange).order_by(StandardChange.code)
        return list(self._session.scalars(statement))

    def highest_code_number(self) -> int:
        """Read the number part of every code ("SC-007" → 7) and take the
        maximum, as for change request references (D30)."""
        number = cast(
            func.substr(StandardChange.code, len(STANDARD_CHANGE_PREFIX) + 1),
            Integer,
        )
        return self._session.scalar(select(func.max(number))) or 0
