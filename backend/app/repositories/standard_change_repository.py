"""Data access for standard changes (the catalogue).

Phase 2 only needs to create rows (for the seed). Later phases add the queries
their services need to the protocol and the class.
"""

from __future__ import annotations

from typing import Protocol

from app.models import StandardChange
from app.repositories.base import SqlAlchemyRepository


class StandardChangeRepository(Protocol):
    """Interface for standard changes (the catalogue) data access."""

    def get(self, entity_id: int) -> StandardChange | None:
        """Return the row with this ID, or None."""
        ...

    def add(self, entity: StandardChange) -> StandardChange:
        """Stage a new row."""
        ...


class SqlAlchemyStandardChangeRepository(SqlAlchemyRepository[StandardChange]):
    """``StandardChangeRepository`` backed by SQLAlchemy."""

    model = StandardChange
