"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.config import TestingConfig

INDEX_HTML = '<!doctype html><html lang="en-GB"><body>SPA</body></html>'


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    """A fake React build: ``index.html`` plus one asset file."""
    build = tmp_path / "dist"
    (build / "assets").mkdir(parents=True)
    (build / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (build / "assets" / "app.js").write_text("console.log('hi');", encoding="utf-8")
    return build


@pytest.fixture
def app(static_dir: Path, tmp_path: Path) -> Flask:
    """An app using the testing config and a temporary SQLite file."""
    return create_app(
        TestingConfig,
        overrides={
            "STATIC_DIR": static_dir,
            "DATABASE_URL": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        },
    )


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """A Flask test client for the app."""
    return app.test_client()
