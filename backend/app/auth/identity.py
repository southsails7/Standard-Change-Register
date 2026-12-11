"""The signed-in user, as seen by routes and services."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import User
from app.models.enums import Role


@dataclass(frozen=True)
class AuthenticatedUser:
    """A read-only snapshot of the signed-in user, passed to services as the
    actor. Implements the interface Flask-Login expects."""

    id: int
    name: str
    email: str
    role: Role

    @classmethod
    def from_model(cls, user: User) -> AuthenticatedUser:
        return cls(id=user.id, name=user.name, email=user.email, role=Role(user.role))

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
        return False

    def get_id(self) -> str:
        """The value Flask-Login stores in the session cookie."""
        return str(self.id)
