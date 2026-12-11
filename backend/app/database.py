"""Database engine and per-request session (used only by repositories)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask
from sqlalchemy import Engine, create_engine, event, make_url
from sqlalchemy.orm import Session, scoped_session, sessionmaker
from sqlalchemy.pool import StaticPool


class Database:
    """One per app, in ``app.extensions["database"]``. The session is
    removed when each request ends."""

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
        if self._session_factory is None:
            raise RuntimeError("Database.init_app() has not been called.")
        return self._session_factory()

    def _remove_session(self, _exc: BaseException | None = None) -> None:
        if self._session_factory is not None:
            self._session_factory.remove()


def _engine_options(url: str) -> dict[str, Any]:
    """Gunicorn threads share the engine, so SQLite needs
    ``check_same_thread=False``; in-memory SQLite also needs one shared
    connection, or each new connection would see an empty database."""
    if not url.startswith("sqlite"):
        return {"pool_pre_ping": True}
    options: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
    if url in ("sqlite://", "sqlite:///:memory:"):
        options["poolclass"] = StaticPool
    return options


def _ensure_sqlite_folder(url: str) -> None:
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database not in (
        None,
        "",
        ":memory:",
    ):
        Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")  # SQLite leaves them off by default
    cursor.close()
