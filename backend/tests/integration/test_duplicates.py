"""Integration tests for unique rules under concurrency: a clash with a
unique constraint is a 409 (``DuplicateError``), never a 500, and generated
numbers are retried."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from flask import Flask
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Database
from app.exceptions import DuplicateError
from app.models import ChangeRequest, Product
from app.repositories.base import SqlAlchemyUnitOfWork, _is_unique_violation
from app.repositories.change_request_repository import (
    SqlAlchemyChangeRequestRepository,
)
from app.repositories.product_repository import SqlAlchemyProductRepository
from app.services.references import change_request_reference, save_with_next_number
from tests.conftest import run_migrations, sqlite_url


def _change(reference: str, product_id: int = 1) -> ChangeRequest:
    return ChangeRequest(
        reference=reference,
        title="Add reset button",
        description="Adds a reset button to the search form.",
        product_id=product_id,
        requester_id=1,
        status="draft",
        planned_date=date(2026, 12, 8),
    )


def test_a_duplicate_reference_is_a_duplicate_error(session: Session) -> None:
    repository = SqlAlchemyChangeRequestRepository(lambda: session)
    taken = session.scalars(select(ChangeRequest.reference)).first()

    with pytest.raises(DuplicateError):
        repository.add(_change(taken))

    # Rolled back, so the session can carry on.
    assert session.scalars(select(ChangeRequest)).first() is not None


def test_other_integrity_errors_are_not_disguised(session: Session) -> None:
    repository = SqlAlchemyChangeRequestRepository(lambda: session)

    with pytest.raises(IntegrityError):  # unknown product: a bug, not a clash
        repository.add(_change("CR-9999", product_id=999))
    session.rollback()


def test_a_reference_taken_by_another_request_is_retried(app: Flask) -> None:
    """Two real sessions: the rival commits the next reference after ours has
    read the highest number, as when two engineers save at the same moment."""
    engine = app.extensions[Database.EXTENSION_KEY].engine
    with Session(engine) as ours, Session(engine) as rival:
        repository = SqlAlchemyChangeRequestRepository(lambda: ours)
        start = repository.highest_reference_number()
        rival_reference = change_request_reference(start + 1)
        reads = 0

        def highest_number() -> int:
            nonlocal reads
            reads += 1
            number = repository.highest_reference_number()
            if reads == 1:  # the rival saves between our read and our insert
                rival.add(_change(rival_reference))
                rival.commit()
            return number

        change = save_with_next_number(
            highest_number,
            lambda number: repository.add(_change(change_request_reference(number))),
        )
        ours.commit()
        saved_reference = change.reference

    assert reads == 2
    assert saved_reference == change_request_reference(start + 2)


@pytest.mark.parametrize("name", ["case portal", "CASE PORTAL"])
def test_product_names_are_unique_ignoring_case(session: Session, name: str) -> None:
    repository = SqlAlchemyProductRepository(lambda: session)

    with pytest.raises(DuplicateError):
        repository.add(Product(name=name, is_active=True))


def test_a_rename_that_clashes_fails_at_commit(session: Session) -> None:
    product = session.scalars(select(Product).where(Product.name == "Platform")).one()
    product.name = "CASE PORTAL"

    with pytest.raises(DuplicateError):
        SqlAlchemyUnitOfWork(lambda: session).commit()


def test_migration_creates_the_case_insensitive_index(tmp_path: Path) -> None:
    # Alembic cannot compare expression indexes on SQLite, so
    # test_migrations_match_the_models skips this one: check it here.
    url = sqlite_url(tmp_path / "names.db")
    run_migrations(url)
    engine = create_engine(url)
    with engine.connect() as connection:
        sql = connection.scalar(
            text("SELECT sql FROM sqlite_master WHERE name = 'uq_products_name_lower'")
        )
    engine.dispose()

    assert sql is not None and "UNIQUE" in sql and "lower(name)" in sql


class _PostgresError(Exception):
    def __init__(self, sqlstate: str) -> None:
        super().__init__(sqlstate)
        self.sqlstate = sqlstate


@pytest.mark.parametrize(
    ("sqlstate", "is_duplicate"), [("23505", True), ("23503", False)]
)
def test_postgres_unique_violations_are_recognised(
    sqlstate: str, is_duplicate: bool
) -> None:
    error = IntegrityError("INSERT ...", {}, _PostgresError(sqlstate))

    assert _is_unique_violation(error) is is_duplicate
