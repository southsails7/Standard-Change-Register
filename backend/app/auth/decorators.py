"""Route decorators for authentication and role checks."""

from __future__ import annotations

import logging
from functools import wraps
from typing import Callable, ParamSpec, TypeVar

from flask_login import current_user

from app.auth.identity import AuthenticatedUser
from app.exceptions import AuthenticationError, PermissionDeniedError
from app.models.enums import Role

logger = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

SIGN_IN_MESSAGE = "Please sign in to continue."
FORBIDDEN_MESSAGE = "You do not have permission to do that."


def role_required(*roles: Role) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Allow a route only for signed-in users with one of ``roles``.

    With no roles, any signed-in user is allowed. Returns 401 for anonymous
    visitors and 403 (logged as a refused action) for the wrong role.
    Ownership checks ("only the requester ...") belong in services, because
    they depend on the data, not just the role.
    """

    def decorator(view: Callable[P, R]) -> Callable[P, R]:
        @wraps(view)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            if not current_user.is_authenticated:
                raise AuthenticationError(SIGN_IN_MESSAGE)
            if roles and current_user.role not in roles:
                logger.warning(
                    "Refused %s: role %s is not one of %s",
                    view.__name__,
                    current_user.role,
                    [role.value for role in roles],
                )
                raise PermissionDeniedError(FORBIDDEN_MESSAGE)
            return view(*args, **kwargs)

        return wrapper

    return decorator


#: Any signed-in user, whatever their role.
login_required = role_required()


def current_actor() -> AuthenticatedUser:
    """Return the signed-in user (call only inside a protected route)."""
    user = current_user._get_current_object()  # unwrap Flask-Login's proxy
    if not isinstance(user, AuthenticatedUser):
        raise AuthenticationError(SIGN_IN_MESSAGE)
    return user
