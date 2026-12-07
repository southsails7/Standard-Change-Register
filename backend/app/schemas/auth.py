"""Schemas for the authentication endpoints."""

from __future__ import annotations

import re

from pydantic import ConfigDict, Field, field_validator

from app.models.enums import Role
from app.schemas.base import RequestSchema, ResponseSchema

#: Deliberately simple: one "@", something either side, a dot in the domain.
#: Whether the account exists is decided by the service, not by this pattern.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EMAIL_FORMAT_MESSAGE = (
    "Enter an email address in the correct format, like name@standardchangeregister.com"
)


class LoginRequest(RequestSchema):
    """Body of ``POST /api/auth/login``."""

    # Passwords are not trimmed: spaces may be part of a password.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    email: str = Field(title="Email address", min_length=1, max_length=254)
    password: str = Field(title="Password", min_length=1, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalise_email(cls, value: object) -> object:
        """Trim and lower-case the email so lookups are case-insensitive."""
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def check_email_format(cls, value: str) -> str:
        """Reject values that are clearly not email addresses."""
        if not EMAIL_PATTERN.match(value):
            raise ValueError(EMAIL_FORMAT_MESSAGE)
        return value


class UserResponse(ResponseSchema):
    """The signed-in user, as returned by login and ``/api/auth/me``."""

    id: int
    name: str
    email: str
    role: Role


class CsrfResponse(ResponseSchema):
    """Body of ``GET /api/auth/csrf``."""

    csrf_token: str


class MessageResponse(ResponseSchema):
    """A plain confirmation message, e.g. after signing out."""

    message: str
