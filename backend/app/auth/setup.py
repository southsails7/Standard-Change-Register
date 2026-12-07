"""Authentication set-up: Flask-Login session handling and CSRF protection."""

from __future__ import annotations

from flask import Flask

from app.auth.decorators import SIGN_IN_MESSAGE
from app.auth.identity import AuthenticatedUser
from app.container import get_services
from app.exceptions import AuthenticationError
from app.extensions import csrf, login_manager


def init_auth(app: Flask) -> None:
    """Attach Flask-Login and CSRF protection to ``app``.

    CSRF protects every POST/PATCH/PUT/DELETE. The SPA gets a token from
    ``GET /api/auth/csrf`` and sends it in the ``X-CSRFToken`` header.
    """
    login_manager.init_app(app)
    csrf.init_app(app)


@login_manager.user_loader
def load_user(user_id: str) -> AuthenticatedUser | None:
    """Rebuild the signed-in user from the ID stored in the session cookie."""
    if not user_id.isdigit():
        return None
    return get_services().auth.load_user(int(user_id))


@login_manager.unauthorized_handler
def unauthorized() -> None:
    """Return the JSON 401 envelope instead of redirecting to a login page."""
    raise AuthenticationError(SIGN_IN_MESSAGE)
