"""Integration tests for /api/auth/* (US1, US10) via the Flask test client."""

from __future__ import annotations

from datetime import timedelta

from flask import Flask
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, User
from tests.helpers import ENGINEER, REVIEWER, ApiClient

LOGIN = "/api/auth/login"


def audit_actions(session: Session, email: str) -> list[str]:
    """Audit actions recorded for a user, oldest first."""
    session.expire_all()
    user = session.scalars(select(User).where(User.email == email)).one()
    rows = session.scalars(
        select(AuditLog).where(AuditLog.user_id == user.id).order_by(AuditLog.id)
    )
    return [row.action for row in rows]


# --- CSRF ---------------------------------------------------------------------
def test_csrf_endpoint_issues_a_token(api: ApiClient) -> None:
    response = api.get("/api/auth/csrf")

    assert response.status_code == 200
    assert len(response.get_json()["csrf_token"]) > 20


def test_post_without_csrf_token_is_refused(api: ApiClient) -> None:
    response = api.client.post(LOGIN, json={"email": ENGINEER[0], "password": "x"})

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "CSRF_FAILED"


# --- login validation -----------------------------------------------------------
def test_login_with_non_json_body_is_400(api: ApiClient) -> None:
    response = api.post(LOGIN, data="email=x", content_type="text/plain")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "BAD_REQUEST"


def test_login_validation_errors_are_422_with_fields(api: ApiClient) -> None:
    response = api.post(LOGIN, {"email": "not-an-email", "password": ""})

    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert set(error["fields"]) == {"email", "password"}


# --- login outcomes -------------------------------------------------------------
def test_login_success_returns_user_and_secure_cookie(api: ApiClient) -> None:
    response = api.login(ENGINEER)

    assert response.get_json() == {
        "id": 1,
        "name": "Alice W",
        "email": "alice.w@standardchangeregister.com",
        "role": "engineer",
    }
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    assert "Expires=" in cookie  # a permanent (30-minute rolling) session


def test_login_wrong_password_is_401_generic_and_audited(
    api: ApiClient, session: Session
) -> None:
    response = api.post(LOGIN, {"email": ENGINEER[0], "password": "wrong"})

    assert response.status_code == 401
    assert response.get_json()["error"]["message"] == (
        "Email address or password is incorrect."
    )
    assert audit_actions(session, ENGINEER[0])[-1] == "LOGIN_FAILED"


def test_login_unknown_email_gives_the_same_message(api: ApiClient) -> None:
    response = api.post(
        LOGIN, {"email": "nobody@standardchangeregister.com", "password": "x"}
    )

    assert response.status_code == 401
    assert response.get_json()["error"]["message"] == (
        "Email address or password is incorrect."
    )


def test_five_failures_lock_the_account_with_429(
    api: ApiClient, session: Session
) -> None:
    for _ in range(4):
        assert (
            api.post(LOGIN, {"email": ENGINEER[0], "password": "x"}).status_code == 401
        )

    locked = api.post(LOGIN, {"email": ENGINEER[0], "password": "x"})
    still_locked = api.post(LOGIN, {"email": ENGINEER[0], "password": ENGINEER[1]})

    assert locked.status_code == 429
    assert locked.get_json()["error"]["code"] == "ACCOUNT_LOCKED"
    assert still_locked.status_code == 429
    assert "ACCOUNT_LOCKED" in audit_actions(session, ENGINEER[0])


def test_inactive_user_cannot_sign_in(api: ApiClient, session: Session) -> None:
    user = session.scalars(select(User).where(User.email == ENGINEER[0])).one()
    user.is_active = False
    session.commit()

    response = api.post(LOGIN, {"email": ENGINEER[0], "password": ENGINEER[1]})

    assert response.status_code == 401


def test_successful_login_is_audited(api: ApiClient, session: Session) -> None:
    api.login(REVIEWER)

    assert audit_actions(session, REVIEWER[0])[-1] == "LOGIN_SUCCESS"


# --- session --------------------------------------------------------------------
def test_me_requires_sign_in(api: ApiClient) -> None:
    response = api.get("/api/auth/me")

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHENTICATED"


def test_me_returns_the_signed_in_user(api: ApiClient) -> None:
    api.login(REVIEWER)

    response = api.get("/api/auth/me")

    assert response.status_code == 200
    assert response.get_json()["role"] == "reviewer"


def test_logout_ends_the_session_and_is_audited(
    api: ApiClient, session: Session
) -> None:
    api.login(ENGINEER)

    response = api.post("/api/auth/logout")

    assert response.status_code == 200
    assert response.get_json() == {"message": "You have signed out."}
    assert api.get("/api/auth/me").status_code == 401
    assert audit_actions(session, ENGINEER[0])[-1] == "LOGOUT"


def test_logout_requires_sign_in(api: ApiClient) -> None:
    assert api.post("/api/auth/logout").status_code == 401


def test_session_lifetime_is_30_minutes(app: Flask) -> None:
    assert app.permanent_session_lifetime == timedelta(minutes=30)
    assert app.config["SESSION_REFRESH_EACH_REQUEST"] is True


def test_expired_session_is_rejected_by_the_server(app: Flask, api: ApiClient) -> None:
    api.login(ENGINEER)
    # Any cookie older than the lifetime is refused, even if the browser sends it.
    app.permanent_session_lifetime = timedelta(seconds=-1)

    assert api.get("/api/auth/me").status_code == 401


def test_log_lines_include_the_signed_in_user_id(app: Flask, api: ApiClient) -> None:
    from flask import g

    @app.get("/whoami-log")
    def whoami() -> dict[str, str]:
        return {"user_id": g.get("user_id", "-")}

    api.login(ENGINEER)

    assert api.get("/whoami-log").get_json() == {"user_id": "1"}
