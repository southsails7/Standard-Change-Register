"""Configuration from environment variables. Local defaults apply only in
development and tests; production refuses to start without real values."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_STATIC_DIR = BASE_DIR.parent / "frontend" / "dist"


DEMO_PASSWORD_SETTINGS = (
    "DEMO_ENGINEER_PASSWORD",
    "DEMO_REVIEWER_PASSWORD",
    "DEMO_REVIEWER2_PASSWORD",
    "DEMO_ADMIN_PASSWORD",
)


def _sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


class BaseConfig:
    ENV_NAME = "base"
    TESTING = False

    SECRET_KEY: str | None = os.environ.get("SECRET_KEY")
    DATABASE_URL = os.environ.get(
        "DATABASE_URL", _sqlite_url(BASE_DIR / "instance" / "app.db")
    )
    STATIC_DIR = Path(os.environ.get("STATIC_DIR", DEFAULT_STATIC_DIR))
    APP_VERSION = os.environ.get("APP_VERSION", "dev")

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_DIR = Path(os.environ.get("LOG_DIR", BASE_DIR / "logs"))
    LOG_TO_FILE = True

    # Session cookie: HttpOnly and SameSite=Lax everywhere, Secure in production.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = True
    # 30 minutes of inactivity (US1); refreshed on every request.
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = True

    # CSRF: the SPA sends the token in this header. The token stays valid for
    # the whole session (the session itself expires after 30 idle minutes).
    WTF_CSRF_HEADERS = ["X-CSRFToken"]
    WTF_CSRF_TIME_LIMIT = None

    # Lockout (US1): 5 failed sign-ins lock the account for 15 minutes.
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCK_MINUTES = 15

    # Demo account passwords for the seed. Required outside development.
    DEMO_ENGINEER_PASSWORD = os.environ.get("DEMO_ENGINEER_PASSWORD")
    DEMO_REVIEWER_PASSWORD = os.environ.get("DEMO_REVIEWER_PASSWORD")
    DEMO_REVIEWER2_PASSWORD = os.environ.get("DEMO_REVIEWER2_PASSWORD")
    DEMO_ADMIN_PASSWORD = os.environ.get("DEMO_ADMIN_PASSWORD")

    @classmethod
    def validate(cls) -> None:
        """Raise ``RuntimeError`` if a required setting is missing."""
        if not cls.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY must be set (only FLASK_ENV=development has a default)."
            )


class DevelopmentConfig(BaseConfig):
    """Local development: insecure defaults are acceptable here only."""

    ENV_NAME = "development"
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-secret-key")
    # Local development runs over plain HTTP, so the cookie cannot be Secure.
    SESSION_COOKIE_SECURE = False
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG")
    # Local-only demo passwords (listed in the README); never used in production.
    DEMO_ENGINEER_PASSWORD = os.environ.get("DEMO_ENGINEER_PASSWORD", "Engineer-demo-1")
    DEMO_REVIEWER_PASSWORD = os.environ.get("DEMO_REVIEWER_PASSWORD", "Reviewer-demo-1")
    DEMO_REVIEWER2_PASSWORD = os.environ.get(
        "DEMO_REVIEWER2_PASSWORD", "Reviewer-demo-2"
    )
    DEMO_ADMIN_PASSWORD = os.environ.get("DEMO_ADMIN_PASSWORD", "Admin-demo-1")


class TestingConfig(BaseConfig):
    """Automated tests: in-memory style settings, no log file."""

    ENV_NAME = "testing"
    TESTING = True
    SECRET_KEY = "test-secret-key"
    DATABASE_URL = "sqlite://"
    SESSION_COOKIE_SECURE = False
    LOG_TO_FILE = False
    DEMO_ENGINEER_PASSWORD = "test-engineer-pw"
    DEMO_REVIEWER_PASSWORD = "test-reviewer-pw"
    DEMO_REVIEWER2_PASSWORD = "test-reviewer2-pw"
    DEMO_ADMIN_PASSWORD = "test-admin-pw"


class ProductionConfig(BaseConfig):
    """Production (Render): every secret must come from the environment."""

    ENV_NAME = "production"


_CONFIGS: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[BaseConfig]:
    """An unknown or missing name means production, so it fails safe."""
    name = (env_name or os.environ.get("FLASK_ENV") or "production").lower()
    return _CONFIGS.get(name, ProductionConfig)
