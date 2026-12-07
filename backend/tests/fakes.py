"""In-memory fakes for unit-testing services without a database.

Each fake satisfies the same ``Protocol`` as the real repository, which is
what dependency inversion makes possible.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.clock import LONDON
from app.models import AuditLog, User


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
