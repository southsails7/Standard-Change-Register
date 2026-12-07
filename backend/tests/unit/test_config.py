"""Unit tests for configuration selection and validation."""

import pytest

from app.config import (
    DevelopmentConfig,
    ProductionConfig,
    TestingConfig,
    get_config,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("development", DevelopmentConfig),
        ("testing", TestingConfig),
        ("production", ProductionConfig),
        ("PRODUCTION", ProductionConfig),
        ("something-else", ProductionConfig),
    ],
)
def test_get_config_by_name(name: str, expected: type) -> None:
    assert get_config(name) is expected


def test_get_config_defaults_to_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FLASK_ENV", raising=False)

    assert get_config() is ProductionConfig


def test_production_requires_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", None)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        ProductionConfig.validate()


def test_development_has_insecure_default_and_non_secure_cookie() -> None:
    DevelopmentConfig.validate()

    assert DevelopmentConfig.SESSION_COOKIE_SECURE is False


def test_production_cookie_is_secure_httponly_lax() -> None:
    assert ProductionConfig.SESSION_COOKIE_SECURE is True
    assert ProductionConfig.SESSION_COOKIE_HTTPONLY is True
    assert ProductionConfig.SESSION_COOKIE_SAMESITE == "Lax"
