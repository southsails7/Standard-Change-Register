"""In-memory fakes for unit-testing services without a database.

Each fake satisfies the same ``Protocol`` as the real repository, which is
what dependency inversion makes possible.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.clock import LONDON
from app.models import AuditLog, ChangeRequest, Product, Review, StandardChange, User
from app.models.enums import ChangeStatus
from app.repositories.change_request_repository import ChangeRequestFilters
from app.repositories.pagination import Page, PageRequest


class FixedClock:
    """A clock that only moves when the test says so."""

    def __init__(self, now: datetime | None = None) -> None:
        self.current = now or datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)

    def now(self) -> datetime:
        """Return the fixed time."""
        return self.current

    def today(self) -> date:
        """Return the fixed date in Europe/London."""
        return self.current.astimezone(LONDON).date()

    def advance(self, **kwargs: float) -> None:
        """Move time forward, e.g. ``advance(minutes=15)``."""
        self.current += timedelta(**kwargs)


class FakeHasher:
    """Instant, reversible "hashing" (never use outside tests)."""

    def hash(self, password: str) -> str:
        """Return a recognisable fake hash."""
        return f"hashed:{password}"

    def verify(self, password_hash: str, password: str) -> bool:
        """Compare against the fake hash."""
        return password_hash == f"hashed:{password}"


class FakeUnitOfWork:
    """Counts commits so tests can check a service saved its work."""

    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    def commit(self) -> None:
        """Record a commit."""
        self.commits += 1

    def rollback(self) -> None:
        """Record a rollback."""
        self.rollbacks += 1


class FakeUserRepository:
    """Users kept in a dict keyed by ID."""

    def __init__(self, *users: User) -> None:
        self.users: dict[int, User] = {}
        for user in users:
            self.add(user)

    def get(self, entity_id: int) -> User | None:
        """Return the user with this ID, or None."""
        return self.users.get(entity_id)

    def get_by_email(self, email: str) -> User | None:
        """Case-insensitive email lookup."""
        return next(
            (u for u in self.users.values() if u.email.lower() == email.lower()), None
        )

    def add(self, entity: User) -> User:
        """Store the user, assigning an ID if it has none."""
        if entity.id is None:
            entity.id = len(self.users) + 1
        self.users[entity.id] = entity
        return entity

    def count(self) -> int:
        """Number of users."""
        return len(self.users)


class FakeAuditRepository:
    """Audit rows appended to a list."""

    def __init__(self) -> None:
        self.entries: list[AuditLog] = []

    def add(self, entry: AuditLog) -> AuditLog:
        """Append the row."""
        self.entries.append(entry)
        return entry

    def actions(self) -> list[str]:
        """The recorded action names, in order."""
        return [entry.action for entry in self.entries]


class FakeEntityRepository:
    """Base for fakes that store rows in a dict and assign IDs on ``add``."""

    def __init__(self, *rows: object) -> None:
        self.rows: dict[int, object] = {}
        for row in rows:
            self.add(row)

    def get(self, entity_id: int):
        """Return the row with this ID, or None."""
        return self.rows.get(entity_id)

    def add(self, entity):
        """Store the row, assigning the next ID if it has none."""
        if entity.id is None:
            entity.id = max(self.rows, default=0) + 1
        self.rows[entity.id] = entity
        return entity


class FakeProductRepository(FakeEntityRepository):
    """Products in memory."""

    def list_active(self) -> list[Product]:
        """Active products by name."""
        return sorted(
            (p for p in self.rows.values() if p.is_active), key=lambda p: p.name
        )

    def list_all(self) -> list[Product]:
        """Every product by name."""
        return sorted(self.rows.values(), key=lambda p: p.name)

    def get_by_name(self, name: str) -> Product | None:
        """Case-insensitive name match."""
        return next(
            (p for p in self.rows.values() if p.name.lower() == name.lower()), None
        )


class FakeStandardChangeRepository(FakeEntityRepository):
    """Catalogue entries in memory."""

    def list_active(self) -> list[StandardChange]:
        """Active entries by code."""
        return sorted(
            (s for s in self.rows.values() if s.is_active), key=lambda s: s.code
        )

    def list_all(self) -> list[StandardChange]:
        """Every entry by code."""
        return sorted(self.rows.values(), key=lambda s: s.code)

    def highest_code_number(self) -> int:
        """Largest number in any "SC-000" code."""
        return max((int(s.code[3:]) for s in self.rows.values()), default=0)


class FakeReviewRepository(FakeEntityRepository):
    """Reviews in memory."""

    def list_for_change_request(self, change_request_id: int) -> list[Review]:
        """A request's reviews (insertion order reversed: newest first)."""
        return [
            r
            for r in reversed(self.rows.values())
            if r.change_request_id == change_request_id
        ]


class FakeChangeRequestRepository(FakeEntityRepository):
    """Change requests in memory."""

    def highest_reference_number(self) -> int:
        """Largest number in any "CR-0000" reference."""
        return max((int(c.reference[3:]) for c in self.rows.values()), default=0)

    def list_page(
        self, page: PageRequest, filters: ChangeRequestFilters | None = None
    ) -> Page[ChangeRequest]:
        """Newest (highest ID) first. Only the requester filter is applied;
        the others are tested against the real repository."""
        self.last_filters = filters
        requester_id = filters.requester_id if filters else None
        rows = [
            c
            for c in sorted(self.rows.values(), key=lambda c: c.id, reverse=True)
            if requester_id is None or c.requester_id == requester_id
        ]
        return _page_of(rows, page)

    def count_by_status(self, requester_id: int | None = None) -> dict[str, int]:
        """Counts per status, optionally only one requester's."""
        counts: dict[str, int] = {}
        for change in self.rows.values():
            if requester_id is None or change.requester_id == requester_id:
                counts[change.status] = counts.get(change.status, 0) + 1
        return counts

    #: The filters passed to the last ``list_page`` call.
    last_filters: ChangeRequestFilters | None = None

    def list_pending_review(self, page: PageRequest) -> Page[ChangeRequest]:
        """Pending requests, oldest (lowest ID) first."""
        rows = sorted(
            (c for c in self.rows.values() if c.status == "pending_review"),
            key=lambda c: c.id,
        )
        return _page_of(rows, page)

    def move_if_status(
        self,
        change: ChangeRequest,
        expected: ChangeStatus,
        target: ChangeStatus,
        at: datetime,
    ) -> bool:
        """Change status if it is still ``expected``. Set ``lose_race`` to
        simulate another reviewer deciding first."""
        if self.lose_race or change.status != expected.value:
            return False
        change.status = target.value
        change.updated_at = at
        return True

    #: When True, ``move_if_status`` behaves as if someone else got there first.
    lose_race = False


def _page_of(rows: list, page: PageRequest) -> Page:
    """Slice ``rows`` into one page."""
    items = rows[page.offset : page.offset + page.page_size]
    return Page(items=items, total=len(rows), page=page.page, page_size=page.page_size)


def make_product(**overrides: object) -> Product:
    """An active product."""
    values: dict[str, object] = {"id": None, "name": "Case Portal", "is_active": True}
    values.update(overrides)
    return Product(**values)


def make_standard_change(**overrides: object) -> StandardChange:
    """An active catalogue entry, SC-004."""
    values: dict[str, object] = {
        "id": None,
        "code": "SC-004",
        "title": "Minor user interface change",
        "is_active": True,
    }
    values.update(overrides)
    return StandardChange(**values)


def make_change_request(**overrides: object) -> ChangeRequest:
    """A draft owned by user 1, planned for 8 December 2026."""
    values: dict[str, object] = {
        "id": None,
        "reference": "CR-0001",
        "title": "Add reset button",
        "description": "Adds a reset button to the search form.",
        "product_id": 1,
        "requester_id": 1,
        "standard_change_id": None,
        "risk_level": None,
        "status": "draft",
        "planned_date": date(2026, 12, 8),
    }
    values.update(overrides)
    return ChangeRequest(**values)


def make_user(**overrides: object) -> User:
    """A valid active engineer whose password is "correct-password"."""
    values: dict[str, object] = {
        "id": 1,
        "name": "Alice W",
        "email": "alice.w@standardchangeregister.com",
        "password_hash": "hashed:correct-password",
        "role": "engineer",
        "is_active": True,
        "failed_logins": 0,
        "locked_until": None,
    }
    values.update(overrides)
    return User(**values)
