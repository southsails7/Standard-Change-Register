"""Passwords and session tokens are never written to the logs (security
requirement, section 9): exercises sign-in, a failed sign-in, an authenticated
request and sign-out with every logger at DEBUG, then searches all records."""

from __future__ import annotations

import logging

import pytest
from flask import Flask

from tests.helpers import ENGINEER, ApiClient

WRONG_PASSWORD = "Wrong-password-that-must-not-be-logged-1"


def test_passwords_and_tokens_never_reach_the_logs(
    app: Flask, api: ApiClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)  # the most verbose level, every logger

    api.post("/api/auth/login", {"email": ENGINEER[0], "password": WRONG_PASSWORD})
    api.login(ENGINEER)
    csrf_token = api.csrf_token()
    cookie = api.client.get_cookie(app.config.get("SESSION_COOKIE_NAME", "session"))
    api.get("/api/change-requests")
    api.post("/api/auth/logout")

    assert cookie is not None and cookie.value
    logged = "\n".join(
        f"{record.getMessage()} {record.args!r} {getattr(record, '__dict__', '')!r}"
        for record in caplog.records
    )
    assert caplog.records, "expected the app to log something"
    for secret in (ENGINEER[1], WRONG_PASSWORD, csrf_token, cookie.value):
        assert secret not in logged
