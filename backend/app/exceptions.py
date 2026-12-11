"""Domain exceptions. ``app/errors.py`` maps each to an HTTP status."""

from __future__ import annotations

VALIDATION_MESSAGE = "There is a problem with the information you entered."


class AppError(Exception):
    """Base class for expected, user-facing errors."""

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


class DuplicateError(ConflictError):
    pass


class AccountLockedError(AppError):
    """Too many failed sign-in attempts; the account is temporarily locked."""

    code = "ACCOUNT_LOCKED"
