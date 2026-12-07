"""JSON API blueprints. Routes only handle HTTP; services hold the rules."""

from flask import Blueprint, Flask

from app.api.health import health_bp

#: Every API blueprint, registered under ``/api`` by ``register_api``.
API_BLUEPRINTS: tuple[Blueprint, ...] = (health_bp,)


def register_api(app: Flask) -> None:
    """Register every API blueprint under the ``/api`` prefix."""
    for blueprint in API_BLUEPRINTS:
        app.register_blueprint(blueprint, url_prefix="/api")
