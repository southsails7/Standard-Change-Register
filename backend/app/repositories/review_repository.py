"""Data access for reviews.

Phase 2 only needs to create rows (for the seed). Later phases add the queries
their services need to the protocol and the class.
"""

from __future__ import annotations

from typing import Protocol

from app.models import Review
from app.repositories.base import SqlAlchemyRepository


class ReviewRepository(Protocol):
    """Interface for reviews data access."""

    def get(self, entity_id: int) -> Review | None:
        """Return the row with this ID, or None."""
        ...

    def add(self, entity: Review) -> Review:
        """Stage a new row."""
        ...


class SqlAlchemyReviewRepository(SqlAlchemyRepository[Review]):
    """``ReviewRepository`` backed by SQLAlchemy."""

    model = Review
