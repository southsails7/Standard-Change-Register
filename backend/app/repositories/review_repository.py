"""Data access for reviews."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Review
from app.repositories.base import SqlAlchemyRepository


class ReviewRepository(Protocol):
    def get(self, entity_id: int) -> Review | None: ...

    def add(self, entity: Review) -> Review: ...

    def list_for_change_request(self, change_request_id: int) -> list[Review]: ...


class SqlAlchemyReviewRepository(SqlAlchemyRepository[Review]):
    model = Review

    def list_for_change_request(self, change_request_id: int) -> list[Review]:
        """Newest decision first, with each reviewer loaded."""
        statement = (
            select(Review)
            .options(selectinload(Review.reviewer))
            .where(Review.change_request_id == change_request_id)
            .order_by(Review.decided_at.desc(), Review.id.desc())
        )
        return list(self._session.scalars(statement))
