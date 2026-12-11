"""Declarative base shared by every model."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, MetaData, true
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.clock import utc_now
from app.models.types import UTCDateTime

# Named constraints, so Alembic can alter them on SQLite and Postgres alike.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CreatedAtMixin:
    """Adds a ``created_at`` UTC timestamp set when the row is inserted."""

    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=utc_now, nullable=False
    )


class ActivatableMixin:
    """Soft delete (rule 8): inactive rows leave dropdowns and risk matching
    but stay on existing requests and in the audit trail."""

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
