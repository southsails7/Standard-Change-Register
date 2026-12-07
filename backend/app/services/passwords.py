"""Password hashing, behind an interface so tests can use a fast fake."""

from __future__ import annotations

from typing import Protocol

from werkzeug.security import check_password_hash, generate_password_hash


class PasswordHasher(Protocol):
    """Interface for hashing and checking passwords."""

    def hash(self, password: str) -> str:
        """Return a salted hash of ``password``."""
        ...

    def verify(self, password_hash: str, password: str) -> bool:
        """Return True if ``password`` matches ``password_hash``."""
        ...


class WerkzeugPasswordHasher:
    """``PasswordHasher`` using Werkzeug (scrypt with a random salt).

    Plain-text passwords are never stored or logged.
    """

    def hash(self, password: str) -> str:
        """Hash a password with Werkzeug's default (scrypt) method."""
        return generate_password_hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        """Check a password against a stored hash in constant time."""
        return check_password_hash(password_hash, password)
