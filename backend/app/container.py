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
from app.repositories.audit_repository import (
    SqlAlchemyAuditLogReader,
    SqlAlchemyAuditRepository,
)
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
from app.services.audit_log_service import AuditLogService
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService, LockoutPolicy
from app.services.catalogue_service import CatalogueService
from app.services.change_request_service import (
    ChangeRequestRepositories,
    ChangeRequestService,
)
from app.services.health_service import HealthService
from app.services.passwords import WerkzeugPasswordHasher
from app.services.review_service import ReviewService
from app.services.risk import StandardChangeMatchClassifier

_EXTENSION_KEY = "services"


@dataclass(frozen=True)
class Services:
    """All application services, created once per app."""

    health: HealthService
    audit: AuditService
    audit_log: AuditLogService
    auth: AuthService
    catalogue: CatalogueService
    change_requests: ChangeRequestService
    reviews: ReviewService
    seed: SeedService


def build_services(app: Flask, database: Database) -> Services:
    """Create the services with their real (SQLAlchemy) repositories."""
    sessions: SessionProvider = lambda: database.session  # noqa: E731
    clock = SystemClock()
    hasher = WerkzeugPasswordHasher()
    unit_of_work = SqlAlchemyUnitOfWork(sessions)
    users = SqlAlchemyUserRepository(sessions)
    products = SqlAlchemyProductRepository(sessions)
    standard_changes = SqlAlchemyStandardChangeRepository(sessions)
    change_requests = SqlAlchemyChangeRequestRepository(sessions)
    reviews = SqlAlchemyReviewRepository(sessions)
    audit = AuditService(SqlAlchemyAuditRepository(sessions), clock)
    # The risk rule is chosen here; services only know the RiskClassifier
    # protocol (strategy pattern, open/closed).
    classifier = StandardChangeMatchClassifier(standard_changes)

    return Services(
        health=HealthService(
            SqlAlchemyHealthRepository(sessions), version=app.config["APP_VERSION"]
        ),
        audit=audit,
        audit_log=AuditLogService(
            SqlAlchemyAuditLogReader(sessions), audit, unit_of_work, clock
        ),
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
        catalogue=CatalogueService(products, standard_changes, audit, unit_of_work),
        change_requests=ChangeRequestService(
            ChangeRequestRepositories(
                change_requests=change_requests,
                products=products,
                standard_changes=standard_changes,
                reviews=reviews,
            ),
            classifier,
            audit,
            unit_of_work,
            clock,
        ),
        reviews=ReviewService(change_requests, reviews, audit, unit_of_work, clock),
        seed=SeedService(
            SeedRepositories(
                users=users,
                products=products,
                standard_changes=standard_changes,
                change_requests=change_requests,
                reviews=reviews,
            ),
            classifier,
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
