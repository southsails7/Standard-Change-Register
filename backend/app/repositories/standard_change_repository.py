"""Data access for standard changes (the catalogue)."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import Integer, cast, func, select

from app.models import StandardChange
from app.repositories.base import SqlAlchemyRepository
from app.services.references import STANDARD_CHANGE_PREFIX


class StandardChangeRepository(Protocol):
    def get(self, entity_id: int) -> StandardChange | None: ...

    def add(self, entity: StandardChange) -> StandardChange: ...

    def list_active(self) -> list[StandardChange]: ...

    def list_all(self) -> list[StandardChange]: ...

    def highest_code_number(self) -> int: ...


class SqlAlchemyStandardChangeRepository(SqlAlchemyRepository[StandardChange]):
    model = StandardChange

    def list_active(self) -> list[StandardChange]:
        statement = (
            select(StandardChange)
            .where(StandardChange.is_active)
            .order_by(StandardChange.code)
        )
        return list(self._session.scalars(statement))

    def list_all(self) -> list[StandardChange]:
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
