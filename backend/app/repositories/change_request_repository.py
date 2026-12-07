"""Data access for change requests.

Phase 2 only needs to create rows (for the seed). Later phases add the queries
their services need to the protocol and the class.
"""

from __future__ import annotations

from typing import Protocol

from app.models import ChangeRequest
from app.repositories.base import SqlAlchemyRepository


class ChangeRequestRepository(Protocol):
    """Interface for change requests data access."""

    def get(self, entity_id: int) -> ChangeRequest | None:
        """Return the row with this ID, or None."""
        ...

    def add(self, entity: ChangeRequest) -> ChangeRequest:
        """Stage a new row."""
        ...


class SqlAlchemyChangeRequestRepository(SqlAlchemyRepository[ChangeRequest]):
    """``ChangeRequestRepository`` backed by SQLAlchemy."""

    model = ChangeRequest
