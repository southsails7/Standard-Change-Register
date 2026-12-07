"""Composition root: builds every service with its dependencies.

This is the only place that knows which concrete repository each service gets.
Services depend on ``Protocol`` interfaces, so tests can build them with
in-memory fakes instead (dependency inversion). Later phases add their
services to ``Services`` and ``build_services``.
"""

from __future__ import annotations

from dataclasses import dataclass

from flask import Flask, current_app

from app.clock import SystemClock
from app.config import DEMO_PASSWORD_SETTINGS
from app.database import Database
from app.repositories.audit_repository import SqlAlchemyAuditRepository
from app.repositories.base import SessionProvider, SqlAlchemyUnitOfWork
from app.repositories.change_request_repository import (
    SqlAlchemyChangeRequestRepository,
)
from app.repositories.health_repository import SqlAlchemyHealthRepository
from app.repositories.product_repository import SqlAlchemyProductRepository
from app.repositories.review_repository import SqlAlchemyReviewRepository
from app.repositories.standard_change_repository import (
    SqlAlchemyStandardChangeRepository,
)
from app.repositories.user_repository import SqlAlchemyUserRepository
from app.seed.service import SeedRepositories, SeedService
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService, LockoutPolicy
from app.services.health_service import HealthService
from app.services.passwords import WerkzeugPasswordHasher

_EXTENSION_KEY = "services"


@dataclass(frozen=True)
class Services:
    """All application services, created once per app."""

    health: HealthService
    audit: AuditService
    auth: AuthService
    seed: SeedService


def build_services(app: Flask, database: Database) -> Services:
    """Create the services with their real (SQLAlchemy) repositories."""
    sessions: SessionProvider = lambda: database.session  # noqa: E731
    clock = SystemClock()
    hasher = WerkzeugPasswordHasher()
    unit_of_work = SqlAlchemyUnitOfWork(sessions)
    users = SqlAlchemyUserRepository(sessions)
    audit = AuditService(SqlAlchemyAuditRepository(sessions), clock)

    return Services(
        health=HealthService(
            SqlAlchemyHealthRepository(sessions), version=app.config["APP_VERSION"]
        ),
        audit=audit,
        auth=AuthService(
            users,
            audit,
            unit_of_work,
            hasher,
            clock,
            LockoutPolicy(
                max_attempts=app.config["LOGIN_MAX_ATTEMPTS"],
                lock_minutes=app.config["LOGIN_LOCK_MINUTES"],
            ),
        ),
        seed=SeedService(
            SeedRepositories(
                users=users,
                products=SqlAlchemyProductRepository(sessions),
                standard_changes=SqlAlchemyStandardChangeRepository(sessions),
                change_requests=SqlAlchemyChangeRequestRepository(sessions),
                reviews=SqlAlchemyReviewRepository(sessions),
            ),
            audit,
            unit_of_work,
            hasher,
            clock,
            passwords={name: app.config.get(name) for name in DEMO_PASSWORD_SETTINGS},
        ),
    )


def init_services(app: Flask, database: Database) -> None:
    """Build the services and store them on the app for routes to use."""
    app.extensions[_EXTENSION_KEY] = build_services(app, database)


def get_services() -> Services:
    """Return the services for the current app (used by routes)."""
    return current_app.extensions[_EXTENSION_KEY]
