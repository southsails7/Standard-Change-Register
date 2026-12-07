"""Database engine and per-request session management.

Only repositories use the session this module provides. Routes and services
never import SQLAlchemy directly, which keeps the layers in the architecture
diagram separate.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask
from sqlalchemy import Engine, create_engine, event, make_url
from sqlalchemy.orm import Session, scoped_session, sessionmaker
from sqlalchemy.pool import StaticPool


class Database:
    """Owns the SQLAlchemy engine and a request-scoped session.

    Use ``init_app`` from the app factory. ``session`` returns the session for
    the current request; it is removed automatically when the request ends.
    Each app owns one instance, stored as ``app.extensions["database"]``.
    """

    EXTENSION_KEY = "database"

    def __init__(self) -> None:
        self._engine: Engine | None = None
        self._session_factory: scoped_session[Session] | None = None

    def init_app(self, app: Flask) -> None:
        """Create the engine from ``DATABASE_URL`` and register teardown."""
        url: str = app.config["DATABASE_URL"]
        _ensure_sqlite_folder(url)
        self._engine = create_engine(url, **_engine_options(url))
        if url.startswith("sqlite"):
            event.listen(self._engine, "connect", _enable_sqlite_foreign_keys)
        self._session_factory = scoped_session(
            sessionmaker(bind=self._engine, expire_on_commit=False)
        )
        app.teardown_appcontext(self._remove_session)
        app.extensions[self.EXTENSION_KEY] = self

    @property
    def engine(self) -> Engine:
        """The SQLAlchemy engine (raises if ``init_app`` was not called)."""
        if self._engine is None:
            raise RuntimeError("Database.init_app() has not been called.")
        return self._engine

    @property
    def session(self) -> Session:
        """The session bound to the current request or app context."""
        if self._session_factory is None:
            raise RuntimeError("Database.init_app() has not been called.")
        return self._session_factory()

    def _remove_session(self, _exc: BaseException | None = None) -> None:
        """Close the request's session so connections return to the pool."""
        if self._session_factory is not None:
            self._session_factory.remove()


def _engine_options(url: str) -> dict[str, Any]:
    """Return engine options suitable for the database in ``url``.

    SQLite needs ``check_same_thread=False`` because Gunicorn threads share
    the engine. An in-memory SQLite database also needs a single shared
    connection, or every new connection would see an empty database.
    """
    if not url.startswith("sqlite"):
        return {"pool_pre_ping": True}
    options: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
    if url in ("sqlite://", "sqlite:///:memory:"):
        options["poolclass"] = StaticPool
    return options


def _ensure_sqlite_folder(url: str) -> None:
    """Create the folder for a SQLite database file if it does not exist."""
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database not in (
        None,
        "",
        ":memory:",
    ):
        Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    """Turn on foreign key enforcement, which SQLite leaves off by default."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
