"""Integration tests for the role_required decorator."""

from __future__ import annotations

import pytest
from flask import Flask

from app.auth.decorators import current_actor, login_required, role_required
from app.models.enums import Role
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient


@pytest.fixture
def guarded(app: Flask) -> Flask:
    """Add test routes protected by each kind of check."""

    @app.get("/test/any")
    @login_required
    def any_user() -> dict[str, str]:
        return {"name": current_actor().name}

    @app.get("/test/reviewer")
    @role_required(Role.REVIEWER)
    def reviewer_only() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/test/staff")
    @role_required(Role.REVIEWER, Role.ADMIN)
    def staff_only() -> dict[str, bool]:
        return {"ok": True}

    return app


def test_anonymous_gets_401(guarded: Flask, api: ApiClient) -> None:
    for path in ("/test/any", "/test/reviewer"):
        response = api.get(path)
        assert response.status_code == 401
        assert response.get_json()["error"]["message"] == "Please sign in to continue."


def test_any_signed_in_user_passes_login_required(
    guarded: Flask, api: ApiClient
) -> None:
    api.login(ENGINEER)

    assert api.get("/test/any").get_json() == {"name": "Alice W"}


def test_wrong_role_gets_403_and_is_logged(
    guarded: Flask, api: ApiClient, caplog
) -> None:
    api.login(ENGINEER)

    response = api.get("/test/reviewer")

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"
    assert "Refused reviewer_only" in caplog.text


@pytest.mark.parametrize("account", [REVIEWER, ADMIN])
def test_any_listed_role_is_allowed(
    guarded: Flask, api: ApiClient, account: tuple[str, str]
) -> None:
    api.login(account)

    assert api.get("/test/staff").status_code == 200


def test_current_actor_outside_sign_in_raises(app: Flask) -> None:
    from app.exceptions import AuthenticationError

    with app.test_request_context("/"):
        with pytest.raises(AuthenticationError):
            current_actor()
