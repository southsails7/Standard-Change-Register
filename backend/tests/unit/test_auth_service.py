"""Unit tests for AuthService (US1) using in-memory fakes."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from app.auth.identity import AuthenticatedUser
from app.exceptions import AccountLockedError, AuthenticationError
from app.models.enums import Role
from app.services.audit_service import AuditService
from app.services.auth_service import (
    INVALID_CREDENTIALS_MESSAGE,
    AuthService,
    LockoutPolicy,
)
from tests.fakes import (
    FakeAuditRepository,
    FakeHasher,
    FakeUnitOfWork,
    FakeUserRepository,
    FixedClock,
    make_user,
)


class Harness:
    """Builds an AuthService around fakes and exposes them for assertions."""

    def __init__(self, **user_overrides: object) -> None:
        self.user = make_user(**user_overrides)
        self.users = FakeUserRepository(self.user)
        self.audit_repo = FakeAuditRepository()
        self.uow = FakeUnitOfWork()
        self.clock = FixedClock()
        self.service = AuthService(
            self.users,
            AuditService(self.audit_repo, self.clock),
            self.uow,
            FakeHasher(),
            self.clock,
            LockoutPolicy(max_attempts=5, lock_minutes=15),
        )

    def login(self, password: str = "correct-password", email: str | None = None):
        return self.service.login(email or self.user.email, password)

    def fail(self, times: int) -> None:
        """Make ``times`` wrong-password attempts, ignoring the errors."""
        for _ in range(times):
            with pytest.raises((AuthenticationError, AccountLockedError)):
                self.login("wrong-password")


@pytest.fixture
def harness() -> Harness:
    return Harness()


def test_login_success_returns_user_and_audits(harness: Harness) -> None:
    user = harness.login()

    assert user == AuthenticatedUser(
        1, "Alice W", "alice.w@standardchangeregister.com", Role.ENGINEER
    )
    assert harness.audit_repo.actions() == ["LOGIN_SUCCESS"]
    assert harness.uow.commits == 1


def test_login_email_is_case_insensitive(harness: Harness) -> None:
    assert harness.login(email="ALICE.W@standardchangeregister.com").id == 1


def test_unknown_email_gives_generic_error_and_no_audit(harness: Harness) -> None:
    with pytest.raises(AuthenticationError) as error:
        harness.login(email="nobody@standardchangeregister.com")

    assert error.value.message == INVALID_CREDENTIALS_MESSAGE
    assert harness.audit_repo.entries == []


def test_wrong_password_gives_same_generic_error(harness: Harness) -> None:
    with pytest.raises(AuthenticationError) as error:
        harness.login("wrong-password")

    assert error.value.message == INVALID_CREDENTIALS_MESSAGE


def test_wrong_password_counts_and_audits_attempt_number(harness: Harness) -> None:
    harness.fail(2)

    assert harness.user.failed_logins == 2
    assert harness.audit_repo.actions() == ["LOGIN_FAILED", "LOGIN_FAILED"]
    details = json.loads(harness.audit_repo.entries[-1].details)
    assert details == {"reason": "incorrect_password", "attempt": 2, "max_attempts": 5}
    assert harness.uow.commits == 2  # failures are saved even though we raise


def test_inactive_account_is_refused_with_generic_error() -> None:
    harness = Harness(is_active=False)

    with pytest.raises(AuthenticationError) as error:
        harness.login()

    assert error.value.message == INVALID_CREDENTIALS_MESSAGE
    assert json.loads(harness.audit_repo.entries[0].details)["reason"] == (
        "account_inactive"
    )


def test_fifth_failure_locks_account_for_15_minutes(harness: Harness) -> None:
    harness.fail(4)

    with pytest.raises(AccountLockedError) as error:
        harness.login("wrong-password")

    assert harness.user.locked_until == harness.clock.now() + timedelta(minutes=15)
    assert harness.user.failed_logins == 0
    assert harness.audit_repo.actions()[-2:] == ["LOGIN_FAILED", "ACCOUNT_LOCKED"]
    assert "Try again in 15 minutes" in error.value.message


def test_locked_account_refuses_even_the_correct_password(harness: Harness) -> None:
    harness.fail(5)
    harness.clock.advance(minutes=10)

    with pytest.raises(AccountLockedError) as error:
        harness.login()

    assert "Try again in 5 minutes" in error.value.message
    assert json.loads(harness.audit_repo.entries[-1].details)["reason"] == (
        "account_locked"
    )


def test_locked_message_uses_singular_minute(harness: Harness) -> None:
    harness.fail(5)
    harness.clock.advance(minutes=14, seconds=30)

    with pytest.raises(AccountLockedError) as error:
        harness.login()

    assert "Try again in 1 minute." in error.value.message


def test_login_allowed_again_after_lock_expires(harness: Harness) -> None:
    harness.fail(5)
    harness.clock.advance(minutes=15, seconds=1)

    assert harness.login().id == 1
    assert harness.user.locked_until is None
    assert harness.user.failed_logins == 0


def test_success_resets_failed_login_counter(harness: Harness) -> None:
    harness.fail(3)

    harness.login()

    assert harness.user.failed_logins == 0


def test_load_user_returns_active_user(harness: Harness) -> None:
    assert harness.service.load_user(1) == AuthenticatedUser.from_model(harness.user)


@pytest.mark.parametrize("user_id", [99])
def test_load_user_returns_none_for_missing_user(
    harness: Harness, user_id: int
) -> None:
    assert harness.service.load_user(user_id) is None


def test_load_user_returns_none_for_inactive_user() -> None:
    assert Harness(is_active=False).service.load_user(1) is None


def test_logout_is_audited(harness: Harness) -> None:
    harness.service.logout(AuthenticatedUser.from_model(harness.user))

    assert harness.audit_repo.actions() == ["LOGOUT"]
    assert harness.uow.commits == 1
