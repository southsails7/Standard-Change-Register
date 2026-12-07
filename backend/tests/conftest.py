"""Shared pytest fixtures.

The database is migrated with Alembic and seeded **once per test session**
into a template file; each test gets its own copy. That keeps tests isolated
and fast, and every test run also proves the migration and seed work.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy.orm import Session

from app import create_app
from app.config import BASE_DIR, TestingConfig
from app.container import get_services
from app.database import Database
from tests.helpers import ApiClient

INDEX_HTML = '<!doctype html><html lang="en-GB"><body>SPA</body></html>'


def sqlite_url(path: Path) -> str:
    """SQLAlchemy URL for a SQLite file."""
    return f"sqlite:///{path.as_posix()}"


def run_migrations(url: str, revision: str = "head") -> None:
    """Apply Alembic migrations to the database at ``url``."""
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logging"] = False
    command.upgrade(config, revision)


@pytest.fixture(scope="session")
def template_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A migrated and seeded database file, built once and copied per test."""
    path = tmp_path_factory.mktemp("template") / "template.db"
    run_migrations(sqlite_url(path))
    app = create_app(TestingConfig, overrides={"DATABASE_URL": sqlite_url(path)})
    with app.app_context():
        get_services().seed.run()
    app.extensions[Database.EXTENSION_KEY].engine.dispose()
    return path


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    """A fake React build: ``index.html`` plus one asset file."""
    build = tmp_path / "dist"
    (build / "assets").mkdir(parents=True)
    (build / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (build / "assets" / "app.js").write_text("console.log('hi');", encoding="utf-8")
    return build


@pytest.fixture
def db_path(template_db: Path, tmp_path: Path) -> Path:
    """This test's private copy of the seeded database."""
    path = tmp_path / "test.db"
    shutil.copyfile(template_db, path)
    return path


@pytest.fixture
def app(static_dir: Path, db_path: Path) -> Iterator[Flask]:
    """An app using the testing config and this test's database copy."""
    application = create_app(
        TestingConfig,
        overrides={"STATIC_DIR": static_dir, "DATABASE_URL": sqlite_url(db_path)},
    )
    yield application
    application.extensions[Database.EXTENSION_KEY].engine.dispose()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """A plain Flask test client."""
    return app.test_client()


@pytest.fixture
def api(app: Flask) -> ApiClient:
    """A test client that handles CSRF tokens and signing in."""
    return ApiClient(app.test_client())


@pytest.fixture
def session(app: Flask) -> Iterator[Session]:
    """A separate database session for arranging or checking data directly.

    It is bound to the engine rather than held open in an app context: an
    open app context would be shared by every test-client request (Flask
    reuses it), leaking ``flask.g`` between requests.
    """
    engine = app.extensions[Database.EXTENSION_KEY].engine
    with Session(engine, expire_on_commit=False) as db_session:
        yield db_session
