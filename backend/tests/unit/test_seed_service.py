"""Unit tests for SeedService guard rails (the data itself is tested against a
real database in tests/integration/test_seed.py)."""

from __future__ import annotations

import pytest

from app.seed.service import SeedRepositories, SeedService
from app.services.audit_service import AuditService
from tests.fakes import (
    FakeAuditRepository,
    FakeHasher,
    FakeUnitOfWork,
    FakeUserRepository,
    FixedClock,
    make_user,
)


def build_seed(users: FakeUserRepository, passwords: dict[str, str | None]):
    """A SeedService whose other repositories are never reached."""
    unused = object()
    repositories = SeedRepositories(
        users=users,
        products=unused,  # type: ignore[arg-type]
        standard_changes=unused,  # type: ignore[arg-type]
        change_requests=unused,  # type: ignore[arg-type]
        reviews=unused,  # type: ignore[arg-type]
    )
    clock = FixedClock()
    uow = FakeUnitOfWork()
    service = SeedService(
        repositories,
        unused,  # type: ignore[arg-type]  # the classifier is never reached
        AuditService(FakeAuditRepository(), clock),
        uow,
        FakeHasher(),
        clock,
        passwords,
    )
    return service, uow


def test_seed_skips_a_database_that_already_has_users() -> None:
    service, uow = build_seed(FakeUserRepository(make_user()), passwords={})

    assert service.run() is False
    assert uow.commits == 0


def test_seed_names_every_missing_password_variable() -> None:
    service, uow = build_seed(
        FakeUserRepository(), passwords={"DEMO_ADMIN_PASSWORD": "set"}
    )

    with pytest.raises(RuntimeError) as error:
        service.run()

    message = str(error.value)
    assert "DEMO_ENGINEER_PASSWORD" in message
    assert "DEMO_REVIEWER_PASSWORD" in message
    assert "DEMO_ADMIN_PASSWORD" not in message
    assert uow.commits == 0
