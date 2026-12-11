"""Integration tests for the schema: triggers, constraints and migrations (US9)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import DatabaseError, IntegrityError
from sqlalchemy.orm import Session

from app.models import AuditLog, Base, ChangeRequest, Review, User
from tests.conftest import run_migrations, sqlite_url

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


# --- audit log is insert-only ---------------------------------------------------
def test_audit_log_rows_cannot_be_updated(session: Session) -> None:
    with pytest.raises(DatabaseError, match="insert-only"):
        session.execute(text("UPDATE audit_logs SET action = 'TAMPERED'"))
    session.rollback()


def test_audit_log_rows_cannot_be_deleted(session: Session) -> None:
    with pytest.raises(DatabaseError, match="insert-only"):
        session.execute(text("DELETE FROM audit_logs"))
    session.rollback()


def test_audit_log_rows_can_be_inserted(session: Session) -> None:
    before = session.query(AuditLog).count()
    session.add(AuditLog(user_id=1, action="LOGOUT", created_at=NOW))
    session.commit()

    assert session.query(AuditLog).count() == before + 1


# --- CHECK, UNIQUE and foreign key constraints ----------------------------------
def _user(**overrides: object) -> User:
    values: dict[str, object] = {
        "name": "Test User",
        "email": "new.user@standardchangeregister.com",
        "password_hash": "x",
        "role": "engineer",
        "created_at": NOW,
    }
    values.update(overrides)
    return User(**values)


def test_invalid_role_is_rejected(session: Session) -> None:
    session.add(_user(role="superuser"))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_duplicate_email_is_rejected(session: Session) -> None:
    session.add(_user(email="alice.w@standardchangeregister.com"))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_invalid_change_request_status_is_rejected(session: Session) -> None:
    change = session.scalars(select(ChangeRequest)).first()
    change.status = "cancelled"
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_rejection_without_comment_is_rejected_by_database(session: Session) -> None:
    session.add(
        Review(
            change_request_id=1,
            reviewer_id=3,
            decision="rejected",
            comment=None,
            decided_at=NOW,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_foreign_keys_are_enforced(session: Session) -> None:
    session.add(
        ChangeRequest(
            reference="CR-9999",
            title="Orphan change",
            description="Refers to a product that does not exist.",
            product_id=999,
            requester_id=1,
            status="draft",
            planned_date=date(2027, 1, 1),
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_timestamps_round_trip_as_utc(session: Session) -> None:
    user = session.get(User, 1)

    assert user.created_at.tzinfo == timezone.utc


# --- migrations -----------------------------------------------------------------
# Alembic cannot reflect expression indexes on SQLite, so it skips
# uq_products_name_lower (with a warning); test_duplicates.py checks it.
@pytest.mark.filterwarnings("ignore:.*expression-based index")
def test_migrations_match_the_models(tmp_path: Path) -> None:
    url = sqlite_url(tmp_path / "check.db")
    run_migrations(url)
    engine = create_engine(url)
    with engine.connect() as connection:
        differences = compare_metadata(
            MigrationContext.configure(connection), Base.metadata
        )
    engine.dispose()

    assert differences == []


def test_migration_creates_required_indexes(tmp_path: Path) -> None:
    url = sqlite_url(tmp_path / "idx.db")
    run_migrations(url)
    engine = create_engine(url)
    inspector = inspect(engine)
    change_indexes = {i["name"] for i in inspector.get_indexes("change_requests")}
    audit_indexes = {i["name"] for i in inspector.get_indexes("audit_logs")}
    engine.dispose()

    assert {
        "ix_change_requests_status",
        "ix_change_requests_requester_id",
        "ix_change_requests_product_id",
        "ix_change_requests_planned_date",
    } <= change_indexes
    assert "ix_audit_logs_created_at" in audit_indexes


def test_migration_downgrades_and_upgrades_cleanly(tmp_path: Path) -> None:
    from alembic import command
    from alembic.config import Config

    from app.config import BASE_DIR

    url = sqlite_url(tmp_path / "roundtrip.db")
    run_migrations(url)
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logging"] = False
    command.downgrade(config, "base")
    engine = create_engine(url)
    tables_after_downgrade = set(inspect(engine).get_table_names())
    engine.dispose()
    run_migrations(url)

    assert tables_after_downgrade <= {"alembic_version"}
