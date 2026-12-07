"""Data access for change requests."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import Integer, cast, func, select
from sqlalchemy.orm import selectinload

from app.models import ChangeRequest
from app.repositories.base import SqlAlchemyRepository
from app.repositories.pagination import Page, PageRequest, paginate
from app.services.references import CHANGE_REQUEST_PREFIX


class ChangeRequestRepository(Protocol):
    """Interface the change request service depends on."""

    def get(self, entity_id: int) -> ChangeRequest | None:
        """Return the request with this ID, or None."""
        ...

    def add(self, entity: ChangeRequest) -> ChangeRequest:
        """Stage a new request (assigns its ID)."""
        ...

    def highest_reference_number(self) -> int:
        """Return the largest CR number used so far (0 if there are none)."""
        ...

    def list_page(
        self, page: PageRequest, requester_id: int | None = None
    ) -> Page[ChangeRequest]:
        """Return one page of requests, newest first.

        Args:
            page: Which page to return.
            requester_id: Only this user's requests; None means everyone's.
        """
        ...


class SqlAlchemyChangeRequestRepository(SqlAlchemyRepository[ChangeRequest]):
    """``ChangeRequestRepository`` backed by SQLAlchemy."""

    model = ChangeRequest

    def highest_reference_number(self) -> int:
        """Read the number part of every reference ("CR-0012" → 12) and take
        the maximum. Works on SQLite and Postgres."""
        number = cast(
            func.substr(ChangeRequest.reference, len(CHANGE_REQUEST_PREFIX) + 1),
            Integer,
        )
        return self._session.scalar(select(func.max(number))) or 0

    def list_page(
        self, page: PageRequest, requester_id: int | None = None
    ) -> Page[ChangeRequest]:
        """Newest first; product, requester and standard change are loaded in
        the same round trip to avoid one query per row."""
        statement = (
            select(ChangeRequest)
            .options(
                selectinload(ChangeRequest.product),
                selectinload(ChangeRequest.requester),
                selectinload(ChangeRequest.standard_change),
            )
            .order_by(ChangeRequest.created_at.desc(), ChangeRequest.id.desc())
        )
        if requester_id is not None:
            statement = statement.where(ChangeRequest.requester_id == requester_id)
        return paginate(self._session, statement, page)
