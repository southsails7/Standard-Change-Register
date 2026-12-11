"""Unit tests for CatalogueService's admin rules (US7, rules 8 and 9),
using in-memory fakes."""

from __future__ import annotations

import json
from dataclasses import dataclass

import pytest

from app.auth.identity import AuthenticatedUser
from app.exceptions import ConflictError, DuplicateError, NotFoundError
from app.models.enums import Role
from app.schemas.catalogue import (
    ProductCreate,
    ProductUpdate,
    StandardChangeCreate,
    StandardChangeUpdate,
)
from app.services.audit_service import AuditService
from app.services.catalogue_service import CatalogueService
from tests.fakes import (
    FakeAuditRepository,
    FakeProductRepository,
    FakeStandardChangeRepository,
    FakeUnitOfWork,
    FixedClock,
    make_product,
    make_standard_change,
)

EVE = AuthenticatedUser(3, "Eve W", "eve.w@example.test", Role.ADMIN)


@dataclass
class Harness:
    service: CatalogueService
    products: FakeProductRepository
    catalogue: FakeStandardChangeRepository
    audit_repo: FakeAuditRepository
    uow: FakeUnitOfWork

    def audit(self) -> list[tuple[str, dict]]:
        return [
            (entry.action, json.loads(entry.details or "{}"))
            for entry in self.audit_repo.entries
        ]


@pytest.fixture
def harness() -> Harness:
    products = FakeProductRepository(
        make_product(id=1, name="Case Portal"),
        make_product(id=2, name="Retired", is_active=False),
    )
    catalogue = FakeStandardChangeRepository(
        make_standard_change(id=4, code="SC-004"),
        make_standard_change(id=7, code="SC-007", is_active=False),
    )
    audit_repo, uow = FakeAuditRepository(), FakeUnitOfWork()
    service = CatalogueService(
        products, catalogue, AuditService(audit_repo, FixedClock()), uow
    )
    return Harness(service, products, catalogue, audit_repo, uow)


# --- lists -------------------------------------------------------------------
def test_admins_see_inactive_items_too(harness: Harness) -> None:
    assert [p.name for p in harness.service.all_products()] == [
        "Case Portal",
        "Retired",
    ]
    assert [p.name for p in harness.service.active_products()] == ["Case Portal"]
    assert [s.code for s in harness.service.all_standard_changes()] == [
        "SC-004",
        "SC-007",
    ]


# --- products ----------------------------------------------------------------
def test_create_product(harness: Harness) -> None:
    product = harness.service.create_product(
        EVE, ProductCreate(name="Payments", description="Card payments.")
    )

    assert product.id == 3 and product.is_active
    assert harness.audit() == [("PRODUCT_CREATED", {"product": "Payments"})]
    assert harness.uow.commits == 1


@pytest.mark.parametrize("name", ["Case Portal", "case portal", "CASE PORTAL"])
def test_duplicate_product_names_are_refused_ignoring_case(
    harness: Harness, name: str
) -> None:
    with pytest.raises(ConflictError, match="A product called Case Portal already"):
        harness.service.create_product(EVE, ProductCreate(name=name))

    assert harness.audit_repo.entries == []


def test_renaming_to_another_products_name_is_refused(harness: Harness) -> None:
    with pytest.raises(ConflictError):
        harness.service.update_product(EVE, 2, ProductUpdate(name="Case portal"))


def test_a_product_can_keep_its_own_name_in_another_case(harness: Harness) -> None:
    product = harness.service.update_product(EVE, 1, ProductUpdate(name="Case portal"))

    assert product.name == "Case portal"
    assert harness.audit() == [
        ("PRODUCT_UPDATED", {"product": "Case portal", "changed": ["name"]})
    ]


def test_deactivate_and_reactivate_a_product(harness: Harness) -> None:
    harness.service.update_product(EVE, 1, ProductUpdate(is_active=False))
    assert harness.products.get(1).is_active is False

    harness.service.update_product(EVE, 1, ProductUpdate(is_active=True))
    assert harness.products.get(1).is_active is True

    assert harness.audit() == [
        ("PRODUCT_DEACTIVATED", {"product": "Case Portal"}),
        ("PRODUCT_REACTIVATED", {"product": "Case Portal"}),
    ]


def test_editing_and_deactivating_together_writes_both_rows(harness: Harness) -> None:
    harness.service.update_product(
        EVE, 1, ProductUpdate(description="Retiring soon.", is_active=False)
    )

    assert [action for action, _ in harness.audit()] == [
        "PRODUCT_UPDATED",
        "PRODUCT_DEACTIVATED",
    ]
    assert harness.uow.commits == 1


def test_an_update_that_changes_nothing_writes_nothing(harness: Harness) -> None:
    harness.service.update_product(
        EVE, 1, ProductUpdate(name="Case Portal", is_active=True)
    )

    assert harness.audit_repo.entries == []
    assert harness.uow.commits == 0


def test_unknown_product_is_not_found(harness: Harness) -> None:
    with pytest.raises(NotFoundError, match="Product not found"):
        harness.service.update_product(EVE, 99, ProductUpdate(name="Anything"))


# --- standard changes --------------------------------------------------------
def test_new_entries_get_the_next_code(harness: Harness) -> None:
    entry = harness.service.create_standard_change(
        EVE,
        StandardChangeCreate(
            title="Log level change", description="Raise or lower a log level."
        ),
    )

    assert entry.code == "SC-008"  # after SC-007, even though it is inactive
    assert entry.created_by == EVE.id
    assert harness.audit() == [
        ("SC_CREATED", {"code": "SC-008", "title": "Log level change"})
    ]


def test_edit_and_deactivate_a_standard_change(harness: Harness) -> None:
    harness.service.update_standard_change(
        EVE, 4, StandardChangeUpdate(title="Minor UI change", is_active=False)
    )

    entry = harness.catalogue.get(4)
    assert (entry.title, entry.is_active) == ("Minor UI change", False)
    assert harness.audit() == [
        ("SC_UPDATED", {"code": "SC-004", "changed": ["title"]}),
        ("SC_DEACTIVATED", {"code": "SC-004"}),
    ]


def test_reactivate_a_standard_change(harness: Harness) -> None:
    harness.service.update_standard_change(EVE, 7, StandardChangeUpdate(is_active=True))

    assert harness.audit() == [("SC_REACTIVATED", {"code": "SC-007"})]


def test_unknown_standard_change_is_not_found(harness: Harness) -> None:
    with pytest.raises(NotFoundError, match="Standard change not found"):
        harness.service.update_standard_change(
            EVE, 99, StandardChangeUpdate(is_active=False)
        )


# --- schemas -----------------------------------------------------------------
def test_blank_product_description_means_none() -> None:
    assert ProductCreate(name="Payments", description="  ").description is None


@pytest.mark.parametrize(
    "body", [{}, {"name": None}, {"is_active": None}], ids=["empty", "name", "active"]
)
def test_product_update_needs_a_real_change(body: dict) -> None:
    with pytest.raises(ValueError):
        ProductUpdate.model_validate(body)


def test_standard_change_needs_a_description() -> None:
    with pytest.raises(ValueError):
        StandardChangeCreate(title="Log level change", description="")


# --- clashes the service's own checks cannot see (two admins at once) ----------
def fail_commit(harness: Harness, monkeypatch: pytest.MonkeyPatch) -> None:
    def commit() -> None:
        raise DuplicateError("taken")

    monkeypatch.setattr(harness.uow, "commit", commit)


def test_a_product_added_at_the_same_moment_is_a_friendly_conflict(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_commit(harness, monkeypatch)

    with pytest.raises(ConflictError, match="A product called Payments already"):
        harness.service.create_product(EVE, ProductCreate(name="Payments"))


def test_a_rename_that_loses_a_race_is_a_friendly_conflict(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_commit(harness, monkeypatch)

    with pytest.raises(ConflictError, match="A product called Payments already"):
        harness.service.update_product(EVE, 1, ProductUpdate(name="Payments"))


def test_a_code_taken_by_a_rival_is_retried(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_add = harness.catalogue.add
    clashed = False

    def add(entity):
        nonlocal clashed
        if clashed:
            return real_add(entity)
        clashed = True
        real_add(make_standard_change(code=entity.code))  # the rival
        raise DuplicateError("taken")

    monkeypatch.setattr(harness.catalogue, "add", add)

    entry = harness.service.create_standard_change(
        EVE,
        StandardChangeCreate(
            title="Log level change", description="Raise or lower a log level."
        ),
    )

    assert entry.code == "SC-009"  # SC-008 went to the rival
