"""Password hashing, behind an interface so tests can use a fast fake."""

from __future__ import annotations

from typing import Protocol

from werkzeug.security import check_password_hash, generate_password_hash


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password_hash: str, password: str) -> bool: ...


class WerkzeugPasswordHasher:
    """``PasswordHasher`` using Werkzeug (scrypt with a random salt).

    Plain-text passwords are never stored or logged.
    """

    def hash(self, password: str) -> str:
        return generate_password_hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        return check_password_hash(password_hash, password)
