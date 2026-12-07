"""Shared repository plumbing: session access and the unit of work."""

from __future__ import annotations

from typing import Callable, Generic, Protocol, TypeVar

from sqlalchemy.orm import Session

from app.models import Base

#: A zero-argument function returning the current request's session.
SessionProvider = Callable[[], Session]

ModelT = TypeVar("ModelT", bound=Base)


class UnitOfWork(Protocol):
    """Transaction boundary used by services.

    Repositories never commit. A service makes all its changes (for example a
    state change *and* its audit row) and then commits once, so either all of
    them are saved or none are.
    """

    def commit(self) -> None:
        """Save every pending change."""
        ...

    def rollback(self) -> None:
        """Discard every pending change."""
        ...


class SqlAlchemyUnitOfWork:
    """``UnitOfWork`` backed by the request's SQLAlchemy session."""

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    def commit(self) -> None:
        """Commit the session's transaction."""
        self._session_provider().commit()

    def rollback(self) -> None:
        """Roll back the session's transaction."""
        self._session_provider().rollback()


class SqlAlchemyRepository(Generic[ModelT]):
    """Base class giving repositories their session and common operations."""

    model: type[ModelT]

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    @property
    def _session(self) -> Session:
        """The session for the current request."""
        return self._session_provider()

    def add(self, entity: ModelT) -> ModelT:
        """Stage a new row and assign its primary key (no commit)."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get(self, entity_id: int) -> ModelT | None:
        """Return the row with this primary key, or None."""
        return self._session.get(self.model, entity_id)
