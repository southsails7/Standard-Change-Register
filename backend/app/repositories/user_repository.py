"""Data access for users."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import func, select

from app.models import User
from app.repositories.base import SqlAlchemyRepository


class UserRepository(Protocol):
    """Interface the auth service depends on."""

    def get(self, entity_id: int) -> User | None:
        """Return the user with this ID, or None."""
        ...

    def get_by_email(self, email: str) -> User | None:
        """Return the user with this email address (case-insensitive), or None."""
        ...

    def add(self, entity: User) -> User:
        """Stage a new user."""
        ...

    def count(self) -> int:
        """Return how many users exist."""
        ...


class SqlAlchemyUserRepository(SqlAlchemyRepository[User]):
    """``UserRepository`` backed by SQLAlchemy.

    Changes to a loaded ``User`` (for example ``failed_logins``) are tracked by
    the session and saved when the service commits its unit of work.
    """

    model = User

    def get_by_email(self, email: str) -> User | None:
        """Look up a user by email, ignoring case."""
        statement = select(User).where(func.lower(User.email) == email.lower())
        return self._session.scalars(statement).first()

    def count(self) -> int:
        """Return the number of users."""
        return self._session.scalar(select(func.count()).select_from(User)) or 0
