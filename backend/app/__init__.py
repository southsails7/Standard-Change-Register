"""Standard Change Register back end: the application factory."""

from __future__ import annotations

import logging
from typing import Any

from flask import Flask

from app.api import register_api
from app.auth.setup import init_auth
from app.config import BaseConfig, get_config
from app.container import init_services
from app.errors import register_error_handlers
from app.database import Database
from app.logging_config import configure_logging
from app.middleware import register_middleware
from app.spa import spa_bp

logger = logging.getLogger(__name__)


def create_app(
    config: type[BaseConfig] | None = None,
    overrides: dict[str, Any] | None = None,
) -> Flask:
    """Create and configure a Flask application.

    Args:
        config: Config class to use. Defaults to the one selected by
            ``FLASK_ENV`` (production if unset).
        overrides: Individual settings to replace, mainly for tests.

    Returns:
        A ready-to-serve Flask app.
    """
    config_class = config or get_config()
    config_class.validate()

    # static_folder=None: the SPA blueprint serves the React build instead.
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_class)
    app.config.update(overrides or {})

    configure_logging(app)
    database = Database()
    database.init_app(app)
    init_services(app, database)
    init_auth(app)
    register_middleware(app)
    register_error_handlers(app)
    register_api(app)
    app.register_blueprint(spa_bp)

    logger.info(
        "Application started (env=%s, version=%s)",
        config_class.ENV_NAME,
        app.config["APP_VERSION"],
    )
    return app
