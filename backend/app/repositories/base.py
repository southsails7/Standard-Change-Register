"""Shared repository plumbing: session access and the unit of work."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Callable, Generic, Protocol, TypeVar

from sqlalchemy import Integer, cast, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.exceptions import DuplicateError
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
        session = self._session_provider()
        with duplicates_as_errors(session):
            session.commit()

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
        """Insert now (flush), so a clash with a unique rule raises
        ``DuplicateError`` here rather than at commit."""
        self._session.add(entity)
        with duplicates_as_errors(self._session):
            self._session.flush()
        return entity

    def get(self, entity_id: int) -> ModelT | None:
        """Return the row with this primary key, or None."""
        return self._session.get(self.model, entity_id)


DUPLICATE_MESSAGE = "Someone else saved the same thing just now. Please try again."


@contextmanager
def duplicates_as_errors(session: Session) -> Iterator[None]:
    """Turn a unique-constraint failure into ``DuplicateError`` (409, not
    500), rolling back first so the session can be used again. Other
    integrity errors are bugs and are left alone."""
    try:
        yield
    except IntegrityError as error:
        if not _is_unique_violation(error):
            raise
        session.rollback()
        raise DuplicateError(DUPLICATE_MESSAGE) from error


def _is_unique_violation(error: IntegrityError) -> bool:
    driver_error = error.orig
    sqlstate = getattr(driver_error, "sqlstate", None) or getattr(
        driver_error, "pgcode", None
    )
    if sqlstate is not None:
        return bool(sqlstate == "23505")  # Postgres unique_violation
    return getattr(driver_error, "sqlite_errorname", "") in (
        "SQLITE_CONSTRAINT_UNIQUE",
        "SQLITE_CONSTRAINT_PRIMARYKEY",
    )


def highest_number(
    session: Session, column: InstrumentedAttribute[str], prefix: str
) -> int:
    """The largest number after ``prefix`` in ``column`` ("CR-0012" → 12), or 0
    if there are no rows. Compared as integers, so "CR-10000" beats "CR-9999".
    Works on SQLite and Postgres."""
    number = cast(func.substr(column, len(prefix) + 1), Integer)
    return session.scalar(select(func.max(number))) or 0
