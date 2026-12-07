"""Sign-in, sign-out and account lockout rules (US1)."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import timedelta

from app.auth.identity import AuthenticatedUser
from app.clock import Clock
from app.exceptions import AccountLockedError, AuthenticationError
from app.models import User
from app.models.enums import AuditAction
from app.repositories.base import UnitOfWork
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.services.passwords import PasswordHasher

logger = logging.getLogger(__name__)

#: One message for every credential failure, so it never reveals whether an
#: email address has an account (US1: "error on wrong details").
INVALID_CREDENTIALS_MESSAGE = "Email address or password is incorrect."


@dataclass(frozen=True)
class LockoutPolicy:
    """How many failures lock an account, and for how long."""

    max_attempts: int = 5
    lock_minutes: int = 15


class AuthService:
    """Checks credentials, applies lockout and audits every attempt."""

    def __init__(
        self,
        users: UserRepository,
        audit: AuditService,
        unit_of_work: UnitOfWork,
        hasher: PasswordHasher,
        clock: Clock,
        policy: LockoutPolicy,
    ) -> None:
        self._users = users
        self._audit = audit
        self._uow = unit_of_work
        self._hasher = hasher
        self._clock = clock
        self._policy = policy
        # Checked against unknown emails so they take as long as real ones.
        self._dummy_hash = hasher.hash("timing-equaliser")

    def login(self, email: str, password: str) -> AuthenticatedUser:
        """Return the user if the credentials are valid.

        Raises:
            AuthenticationError: unknown email, inactive account or wrong
                password (always the same message).
            AccountLockedError: the account is locked, or this failure locked it.
        """
        user = self._users.get_by_email(email)
        if user is None:
            self._hasher.verify(self._dummy_hash, password)
            # No audit row: audit_logs.user_id must refer to a real user.
            logger.warning("Sign-in failed: no account for the email given")
            raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
        if not user.is_active:
            self._record_failure(user, reason="account_inactive")
            raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
        if self._is_locked(user):
            self._record_failure(user, reason="account_locked")
            raise AccountLockedError(self._locked_message(user))
        if not self._hasher.verify(user.password_hash, password):
            self._handle_wrong_password(user)
        return self._complete_login(user)

    def load_user(self, user_id: int) -> AuthenticatedUser | None:
        """Return the active user for a session's user ID, or None."""
        user = self._users.get(user_id)
        if user is None or not user.is_active:
            return None
        return AuthenticatedUser.from_model(user)

    def logout(self, user: AuthenticatedUser) -> None:
        """Audit the sign-out (the route clears the session)."""
        self._audit.record(AuditAction.LOGOUT, user.id)
        self._uow.commit()

    # --- helpers -----------------------------------------------------------
    def _is_locked(self, user: User) -> bool:
        """True while ``locked_until`` is in the future."""
        return user.locked_until is not None and user.locked_until > self._clock.now()

    def _locked_message(self, user: User) -> str:
        """Tell the user how long to wait (rounded up to whole minutes)."""
        assert user.locked_until is not None
        seconds = (user.locked_until - self._clock.now()).total_seconds()
        minutes = max(1, math.ceil(seconds / 60))
        unit = "minute" if minutes == 1 else "minutes"
        return (
            "This account is locked because of too many failed sign-in attempts. "
            f"Try again in {minutes} {unit}."
        )

    def _handle_wrong_password(self, user: User) -> None:
        """Count the failure; lock the account when the limit is reached."""
        user.failed_logins += 1
        attempt = user.failed_logins
        if attempt < self._policy.max_attempts:
            self._record_failure(user, reason="incorrect_password", attempt=attempt)
            raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
        user.failed_logins = 0
        user.locked_until = self._clock.now() + timedelta(
            minutes=self._policy.lock_minutes
        )
        self._audit.record(
            AuditAction.LOGIN_FAILED,
            user.id,
            details=self._failure_details("incorrect_password", attempt),
        )
        self._audit.record(
            AuditAction.ACCOUNT_LOCKED,
            user.id,
            details={"minutes": self._policy.lock_minutes},
        )
        self._uow.commit()
        logger.warning("Account %s locked after %s failed sign-ins", user.id, attempt)
        raise AccountLockedError(self._locked_message(user))

    def _record_failure(
        self, user: User, *, reason: str, attempt: int | None = None
    ) -> None:
        """Audit and commit a failed attempt for a known user."""
        self._audit.record(
            AuditAction.LOGIN_FAILED,
            user.id,
            details=self._failure_details(reason, attempt),
        )
        self._uow.commit()
        logger.warning("Sign-in failed for user %s: %s", user.id, reason)

    def _failure_details(self, reason: str, attempt: int | None) -> dict[str, object]:
        """Audit details for a failure, e.g. attempt 2 of 5."""
        details: dict[str, object] = {"reason": reason}
        if attempt is not None:
            details["attempt"] = attempt
            details["max_attempts"] = self._policy.max_attempts
        return details

    def _complete_login(self, user: User) -> AuthenticatedUser:
        """Reset the lockout counters, audit success and return the user."""
        user.failed_logins = 0
        user.locked_until = None
        self._audit.record(AuditAction.LOGIN_SUCCESS, user.id)
        self._uow.commit()
        logger.info("User %s signed in", user.id)
        return AuthenticatedUser.from_model(user)
