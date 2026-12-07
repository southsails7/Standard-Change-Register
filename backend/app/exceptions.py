"""Domain exceptions raised by services and schemas.

They describe *what* went wrong in business terms and know nothing about HTTP.
``app/errors.py`` is the only place that maps each one to a status code and the
JSON error envelope, which keeps services free of web concerns.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for expected, user-facing errors.

    Attributes:
        code: Stable UPPER_SNAKE_CASE identifier sent to the client.
        message: Plain-English explanation shown to the user.
        fields: Per-field messages, for validation errors only.
    """

    code = "BAD_REQUEST"

    def __init__(self, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.fields = fields


class BadRequestError(AppError):
    """The request is malformed (for example the body is not JSON)."""

    code = "BAD_REQUEST"


class ValidationFailedError(AppError):
    """One or more fields are invalid; ``fields`` says which and why."""

    code = "VALIDATION_ERROR"


class AuthenticationError(AppError):
    """Not signed in, or the email address or password is wrong."""

    code = "UNAUTHENTICATED"


class PermissionDeniedError(AppError):
    """Signed in, but not allowed to do this (wrong role or not the owner)."""

    code = "FORBIDDEN"


class NotFoundError(AppError):
    """The resource does not exist, or the user may not see it."""

    code = "NOT_FOUND"


class ConflictError(AppError):
    """The action is not allowed in the resource's current state."""

    code = "CONFLICT"


class AccountLockedError(AppError):
    """Too many failed sign-in attempts; the account is temporarily locked."""

    code = "ACCOUNT_LOCKED"
