"""Integration tests for ``GET /api/health``."""

from dataclasses import replace

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy.exc import OperationalError

from app.repositories.health_repository import SqlAlchemyHealthRepository
from app.services.health_service import HealthService


def test_health_ok(client: FlaskClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "database": "ok",
        "version": "dev",
    }


def test_health_returns_503_when_database_unreachable(app: Flask) -> None:
    def broken_session():
        raise OperationalError("SELECT 1", {}, Exception("database is locked"))

    services = app.extensions["services"]
    app.extensions["services"] = replace(
        services,
        health=HealthService(SqlAlchemyHealthRepository(broken_session), "dev"),
    )

    response = app.test_client().get("/api/health")

    assert response.status_code == 503
    assert response.get_json() == {
        "status": "degraded",
        "database": "unreachable",
        "version": "dev",
    }
