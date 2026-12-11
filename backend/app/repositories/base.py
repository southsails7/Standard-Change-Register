"""Shared repository plumbing: session access and the unit of work."""

from __future__ import annotations

from typing import Callable, Generic, Protocol, TypeVar

from sqlalchemy.orm import Session

from app.models import Base

SessionProvider = Callable[[], Session]

ModelT = TypeVar("ModelT", bound=Base)


class UnitOfWork(Protocol):
    """Repositories never commit; a service commits a change and its audit
    row together, so both are saved or neither is."""

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class SqlAlchemyUnitOfWork:
    """``UnitOfWork`` backed by the request's SQLAlchemy session."""

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    def commit(self) -> None:
        self._session_provider().commit()

    def rollback(self) -> None:
        self._session_provider().rollback()


class SqlAlchemyRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, session_provider: SessionProvider) -> None:
        self._session_provider = session_provider

    @property
    def _session(self) -> Session:
        return self._session_provider()

    def add(self, entity: ModelT) -> ModelT:
        self._session.add(entity)
        self._session.flush()
        return entity

    def get(self, entity_id: int) -> ModelT | None:
        """Return the row with this primary key, or None."""
        return self._session.get(self.model, entity_id)
