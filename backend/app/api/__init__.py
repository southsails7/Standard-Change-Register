"""JSON API blueprints. Routes only handle HTTP; services hold the rules."""

from flask import Blueprint, Flask

from app.api.admin import admin_bp
from app.api.audit import audit_bp
from app.api.auth import auth_bp
from app.api.catalogue import catalogue_bp
from app.api.change_requests import change_requests_bp
from app.api.dashboard import dashboard_bp
from app.api.health import health_bp
from app.api.reviews import reviews_bp

#: Every API blueprint, registered under ``/api`` by ``register_api``.
API_BLUEPRINTS: tuple[Blueprint, ...] = (
    health_bp,
    auth_bp,
    catalogue_bp,
    change_requests_bp,
    reviews_bp,
    dashboard_bp,
    admin_bp,
    audit_bp,
)


def register_api(app: Flask) -> None:
    """Register every API blueprint under the ``/api`` prefix."""
    for blueprint in API_BLUEPRINTS:
        app.register_blueprint(
            blueprint, url_prefix=f"/api{blueprint.url_prefix or ''}"
        )
