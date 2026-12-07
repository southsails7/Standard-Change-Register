"""Data access for change requests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from sqlalchemy import Integer, Select, cast, func, or_, select, update
from sqlalchemy.orm import selectinload

from app.models import ChangeRequest
from app.models.enums import ChangeStatus
from app.repositories.base import SqlAlchemyRepository
from app.repositories.pagination import Page, PageRequest, escape_like, paginate
from app.services.references import CHANGE_REQUEST_PREFIX


@dataclass(frozen=True)
class ChangeRequestFilters:
    """Optional conditions for the change request list, combined with AND
    (US4, US8). ``None`` means "no condition"."""

    requester_id: int | None = None
    q: str | None = None
    status: ChangeStatus | None = None
    product_id: int | None = None
    planned_from: date | None = None
    planned_to: date | None = None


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
        self, page: PageRequest, filters: ChangeRequestFilters | None = None
    ) -> Page[ChangeRequest]:
        """Return one page of requests matching ``filters``, newest first."""
        ...

    def count_by_status(self, requester_id: int | None = None) -> dict[str, int]:
        """Number of requests in each status (statuses with none are left out).

        Args:
            requester_id: Only this user's requests; None means everyone's.
        """
        ...

    def list_pending_review(self, page: PageRequest) -> Page[ChangeRequest]:
        """Return one page of ``pending_review`` requests, oldest first (US5)."""
        ...

    def move_if_status(
        self,
        change: ChangeRequest,
        expected: ChangeStatus,
        target: ChangeStatus,
        at: datetime,
    ) -> bool:
        """Move ``change`` to ``target`` only if it is still ``expected``.

        The check and the update are one SQL statement, so if two reviewers
        decide at the same moment only one of them succeeds (rule 7).

        Returns:
            True if the status changed; False if someone else changed it first.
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
        self, page: PageRequest, filters: ChangeRequestFilters | None = None
    ) -> Page[ChangeRequest]:
        """Newest first. The free text matches the reference or the title,
        ignoring case; LIKE wildcards typed by the user are matched literally."""
        filters = filters or ChangeRequestFilters()
        statement = self._with_related().order_by(
            ChangeRequest.created_at.desc(), ChangeRequest.id.desc()
        )
        conditions = []
        if filters.requester_id is not None:
            conditions.append(ChangeRequest.requester_id == filters.requester_id)
        if filters.q:
            pattern = f"%{escape_like(filters.q.lower())}%"
            conditions.append(
                or_(
                    func.lower(ChangeRequest.reference).like(pattern, escape="\\"),
                    func.lower(ChangeRequest.title).like(pattern, escape="\\"),
                )
            )
        if filters.status is not None:
            conditions.append(ChangeRequest.status == filters.status.value)
        if filters.product_id is not None:
            conditions.append(ChangeRequest.product_id == filters.product_id)
        if filters.planned_from is not None:
            conditions.append(ChangeRequest.planned_date >= filters.planned_from)
        if filters.planned_to is not None:
            conditions.append(ChangeRequest.planned_date <= filters.planned_to)
        return paginate(self._session, statement.where(*conditions), page)

    def count_by_status(self, requester_id: int | None = None) -> dict[str, int]:
        """One ``GROUP BY status`` query."""
        statement = select(ChangeRequest.status, func.count()).group_by(
            ChangeRequest.status
        )
        if requester_id is not None:
            statement = statement.where(ChangeRequest.requester_id == requester_id)
        return {status: count for status, count in self._session.execute(statement)}

    def list_pending_review(self, page: PageRequest) -> Page[ChangeRequest]:
        """Oldest first, so reviewers work through the queue in order."""
        statement = (
            self._with_related()
            .where(ChangeRequest.status == ChangeStatus.PENDING_REVIEW.value)
            .order_by(ChangeRequest.created_at.asc(), ChangeRequest.id.asc())
        )
        return paginate(self._session, statement, page)

    def move_if_status(
        self,
        change: ChangeRequest,
        expected: ChangeStatus,
        target: ChangeStatus,
        at: datetime,
    ) -> bool:
        """``UPDATE ... WHERE id = :id AND status = :expected``.

        The database applies the condition and the change atomically, so a
        second, concurrent decision updates no rows. The ORM synchronises
        ``change`` with the new values when the update succeeds.
        """
        result = self._session.execute(
            update(ChangeRequest)
            .where(
                ChangeRequest.id == change.id,
                ChangeRequest.status == expected.value,
            )
            .values(status=target.value, updated_at=at)
            .execution_options(synchronize_session="evaluate")
        )
        return result.rowcount == 1

    @staticmethod
    def _with_related() -> Select[tuple[ChangeRequest]]:
        """Load product, requester and standard change in the same round trip,
        to avoid one query per row."""
        return select(ChangeRequest).options(
            selectinload(ChangeRequest.product),
            selectinload(ChangeRequest.requester),
            selectinload(ChangeRequest.standard_change),
        )
