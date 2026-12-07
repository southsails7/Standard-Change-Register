"""Test helpers: a CSRF-aware API client and the seeded demo accounts."""

from __future__ import annotations

from typing import Any

from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from app.config import TestingConfig

#: Seeded accounts and their test passwords (from TestingConfig).
ENGINEER = ("alice.w@standardchangeregister.com", TestingConfig.DEMO_ENGINEER_PASSWORD)
REVIEWER = ("bob.w@standardchangeregister.com", TestingConfig.DEMO_REVIEWER_PASSWORD)
REVIEWER2 = (
    "charlie.w@standardchangeregister.com",
    TestingConfig.DEMO_REVIEWER2_PASSWORD,
)
ADMIN = ("eve.w@standardchangeregister.com", TestingConfig.DEMO_ADMIN_PASSWORD)


class ApiClient:
    """Wraps the Flask test client the way the SPA uses the API.

    State-changing requests automatically carry a fresh ``X-CSRFToken``
    header, exactly as the React client does.
    """

    def __init__(self, client: FlaskClient) -> None:
        self.client = client

    def csrf_token(self) -> str:
        """Fetch a CSRF token for the current session."""
        return self.client.get("/api/auth/csrf").get_json()["csrf_token"]

    def get(self, path: str, **kwargs: Any) -> TestResponse:
        """Send a GET request."""
        return self.client.get(path, **kwargs)

    def post(self, path: str, json: Any = None, **kwargs: Any) -> TestResponse:
        """Send a POST request with a CSRF token."""
        return self._send("post", path, json, **kwargs)

    def patch(self, path: str, json: Any = None, **kwargs: Any) -> TestResponse:
        """Send a PATCH request with a CSRF token."""
        return self._send("patch", path, json, **kwargs)

    def login(self, account: tuple[str, str]) -> TestResponse:
        """Sign in as one of the seeded accounts (asserts success)."""
        email, password = account
        response = self.post("/api/auth/login", {"email": email, "password": password})
        assert response.status_code == 200, response.get_json()
        return response

    def _send(self, method: str, path: str, json: Any, **kwargs: Any) -> TestResponse:
        headers = {"X-CSRFToken": self.csrf_token(), **kwargs.pop("headers", {})}
        return getattr(self.client, method)(path, json=json, headers=headers, **kwargs)
