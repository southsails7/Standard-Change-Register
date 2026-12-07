"""Data access for users."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import func, select

from app.models import User
from app.repositories.base import SqlAlchemyRepository


class UserRepository(Protocol):
    def get(self, entity_id: int) -> User | None: ...

    def get_by_email(self, email: str) -> User | None: ...

    def add(self, entity: User) -> User: ...

    def count(self) -> int: ...


class SqlAlchemyUserRepository(SqlAlchemyRepository[User]):
    """Changes to a loaded ``User`` are saved when the service commits."""

    model = User

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(func.lower(User.email) == email.lower())
        return self._session.scalars(statement).first()

    def count(self) -> int:
        return self._session.scalar(select(func.count()).select_from(User)) or 0
