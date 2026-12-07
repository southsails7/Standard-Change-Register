"""The signed-in user, as seen by routes and services."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import User
from app.models.enums import Role


@dataclass(frozen=True)
class AuthenticatedUser:
    """A lightweight, read-only snapshot of the signed-in user.

    It implements the interface Flask-Login expects (``is_authenticated``,
    ``get_id`` ...), so routes and services work with this simple object
    instead of a database row. Services receive it as the "actor" for
    ownership and role checks.
    """

    id: int
    name: str
    email: str
    role: Role

    @classmethod
    def from_model(cls, user: User) -> AuthenticatedUser:
        """Build the snapshot from a ``User`` row."""
        return cls(id=user.id, name=user.name, email=user.email, role=Role(user.role))

    # --- Flask-Login interface -------------------------------------------
    @property
    def is_authenticated(self) -> bool:
        """Always True: anonymous visitors are a different object."""
        return True

    @property
    def is_active(self) -> bool:
        """Deactivated users never get a snapshot, so this is always True."""
        return True

    @property
    def is_anonymous(self) -> bool:
        """Always False."""
        return False

    def get_id(self) -> str:
        """The value Flask-Login stores in the session cookie."""
        return str(self.id)
