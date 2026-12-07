"""Composition root: builds every service with its dependencies.

This is the only place that knows which concrete repository each service gets.
Services depend on ``Protocol`` interfaces, so tests can build them with
in-memory fakes instead (dependency inversion). Later phases add their
services to ``Services`` and ``build_services``.
"""

from __future__ import annotations

from dataclasses import dataclass

from flask import Flask, current_app

from app.database import Database
from app.repositories.health_repository import SqlAlchemyHealthRepository
from app.services.health_service import HealthService

_EXTENSION_KEY = "services"


@dataclass(frozen=True)
class Services:
    """All application services, created once per app."""

    health: HealthService


def build_services(app: Flask, database: Database) -> Services:
    """Create the services with their real (SQLAlchemy) repositories."""
    return Services(
        health=HealthService(
            SqlAlchemyHealthRepository(lambda: database.session),
            version=app.config["APP_VERSION"],
        ),
    )


def init_services(app: Flask, database: Database) -> None:
    """Build the services and store them on the app for routes to use."""
    app.extensions[_EXTENSION_KEY] = build_services(app, database)


def get_services() -> Services:
    """Return the services for the current app (used by routes)."""
    return current_app.extensions[_EXTENSION_KEY]
