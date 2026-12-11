"""Unit tests for ChangeRequestService: every section 6 rule it owns,
using in-memory fakes (no database, no Flask)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

import pytest

from app.auth.identity import AuthenticatedUser
from app.exceptions import (
    ConflictError,
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ValidationFailedError,
)
from app.models.enums import ChangeStatus, ReviewDecision, Role
from app.models import Review
from app.repositories.pagination import PageRequest
from app.schemas.change_requests import ChangeRequestCreate, ChangeRequestUpdate
from app.services.audit_service import AuditService
from app.services.change_request_service import (
    ChangeRequestRepositories,
    ChangeRequestService,
)
from app.services.risk import StandardChangeMatchClassifier
from tests.fakes import (
    FakeAuditRepository,
    FakeChangeRequestRepository,
    FakeProductRepository,
    FakeReviewRepository,
    FakeStandardChangeRepository,
    FakeUnitOfWork,
    FixedClock,
    make_change_request,
    make_product,
    make_standard_change,
)

ALICE = AuthenticatedUser(1, "Alice W", "alice.w@example.test", Role.ENGINEER)
OTHER_ENGINEER = AuthenticatedUser(4, "Dan W", "dan.w@example.test", Role.ENGINEER)
BOB = AuthenticatedUser(2, "Bob W", "bob.w@example.test", Role.REVIEWER)
EVE = AuthenticatedUser(3, "Eve W", "eve.w@example.test", Role.ADMIN)

TODAY = date(2026, 12, 7)  # FixedClock's date in Europe/London


@dataclass
class Harness:
    """The service plus the fakes behind it, for arranging and asserting."""

    service: ChangeRequestService
    changes: FakeChangeRequestRepository
    reviews: FakeReviewRepository
    audit_repo: FakeAuditRepository
    uow: FakeUnitOfWork
    clock: FixedClock

    def audit_details(self, index: int = -1) -> dict[str, object]:
        """The JSON details of one audit row (default: the latest)."""
        return json.loads(self.audit_repo.entries[index].details)


@pytest.fixture
def harness() -> Harness:
    clock = FixedClock()
    changes = FakeChangeRequestRepository()
    reviews = FakeReviewRepository()
    products = FakeProductRepository(
        make_product(id=1, name="Case Portal"),
        make_product(id=2, name="Retired", is_active=False),
    )
    catalogue = FakeStandardChangeRepository(
        make_standard_change(id=4, code="SC-004"),
        make_standard_change(id=7, code="SC-007", is_active=False),
    )
    audit_repo = FakeAuditRepository()
    uow = FakeUnitOfWork()
    service = ChangeRequestService(
        ChangeRequestRepositories(changes, products, catalogue, reviews),
        StandardChangeMatchClassifier(catalogue),
        AuditService(audit_repo, clock),
        uow,
        clock,
    )
    return Harness(service, changes, reviews, audit_repo, uow, clock)


def new_request(**overrides: object) -> ChangeRequestCreate:
    values: dict[str, object] = {
        "product_id": 1,
        "title": "Add reset button",
        "description": "Adds a reset button to the search form.",
        "planned_date": TODAY,
        "standard_change_id": 4,
    }
    values.update(overrides)
    return ChangeRequestCreate(**values)


def existing(harness: Harness, **overrides: object):
    """Store a request directly, bypassing the service."""
    return harness.changes.add(make_change_request(**overrides))


def field_errors(error: pytest.ExceptionInfo[ValidationFailedError]) -> set[str]:
    return set(error.value.fields or {})


# --- create (US2) ---
def test_create_saves_a_draft_with_the_next_reference(harness: Harness) -> None:
    existing(harness, reference="CR-0012")

    detail = harness.service.create(ALICE, new_request())

    assert detail.change.reference == "CR-0013"
    assert detail.change.status == ChangeStatus.DRAFT
    assert detail.change.requester_id == ALICE.id
    assert detail.change.risk_level is None  # not classified until submitted
    assert harness.audit_repo.actions() == ["CR_CREATED"]
    assert harness.audit_details() == {"reference": "CR-0013"}
    assert harness.uow.commits == 1


def test_first_request_is_cr_0001(harness: Harness) -> None:
    assert harness.service.create(ALICE, new_request()).change.reference == "CR-0001"


def test_create_offers_edit_and_submit(harness: Harness) -> None:
    assert harness.service.create(ALICE, new_request()).actions == ["edit", "submit"]


def test_planned_date_today_is_allowed(harness: Harness) -> None:
    harness.service.create(ALICE, new_request(planned_date=TODAY))


def test_planned_date_in_the_past_is_rejected(harness: Harness) -> None:
    with pytest.raises(ValidationFailedError) as error:
        harness.service.create(ALICE, new_request(planned_date=date(2026, 12, 6)))

    assert error.value.fields == {
        "planned_date": "Planned date must be today or in the future"
    }
    assert harness.uow.commits == 0


def test_today_is_the_uk_date_not_the_utc_date(harness: Harness) -> None:
    # 23:30 UTC on 7 June is already 8 June in London (BST, UTC+1).
    harness.clock.current = harness.clock.current.replace(
        month=6, day=7, hour=23, minute=30
    )

    with pytest.raises(ValidationFailedError):
        harness.service.create(ALICE, new_request(planned_date=date(2026, 6, 7)))


@pytest.mark.parametrize("product_id", [2, 99])
def test_inactive_or_unknown_product_is_rejected(
    harness: Harness, product_id: int
) -> None:
    with pytest.raises(ValidationFailedError) as error:
        harness.service.create(ALICE, new_request(product_id=product_id))

    assert field_errors(error) == {"product_id"}


@pytest.mark.parametrize("standard_change_id", [7, 99])
def test_inactive_or_unknown_standard_change_is_rejected(
    harness: Harness, standard_change_id: int
) -> None:
    with pytest.raises(ValidationFailedError) as error:
        harness.service.create(
            ALICE, new_request(standard_change_id=standard_change_id)
        )

    assert field_errors(error) == {"standard_change_id"}


def test_something_else_needs_no_catalogue_entry(harness: Harness) -> None:
    detail = harness.service.create(ALICE, new_request(standard_change_id=None))

    assert detail.change.standard_change_id is None


# --- view and list ---
def test_engineer_cannot_view_another_engineers_request(harness: Harness) -> None:
    change = existing(harness, requester_id=OTHER_ENGINEER.id)

    with pytest.raises(PermissionDeniedError):
        harness.service.get_for(ALICE, change.id)


@pytest.mark.parametrize("actor", [BOB, EVE])
def test_reviewers_and_admins_can_view_any_request(
    harness: Harness, actor: AuthenticatedUser
) -> None:
    change = existing(harness)

    detail = harness.service.get_for(actor, change.id)

    assert detail.change is change
    assert detail.actions == []  # only the requester can act on it


def test_unknown_request_is_not_found(harness: Harness) -> None:
    with pytest.raises(NotFoundError):
        harness.service.get_for(ALICE, 404)


def test_detail_includes_reviews(harness: Harness) -> None:
    change = existing(harness, status="rejected")
    review = harness.reviews.add(
        Review(
            id=None,
            change_request_id=change.id,
            reviewer_id=BOB.id,
            decision=ReviewDecision.REJECTED.value,
            comment="Scope it down.",
        )
    )

    assert harness.service.get_for(ALICE, change.id).reviews == [review]


def test_engineers_list_only_their_own_requests(harness: Harness) -> None:
    mine = existing(harness, reference="CR-0001")
    existing(harness, reference="CR-0002", requester_id=OTHER_ENGINEER.id)

    page = harness.service.list_for(ALICE, PageRequest())

    assert page.items == [mine]
    assert page.total == 1


@pytest.mark.parametrize("actor", [BOB, EVE])
def test_reviewers_and_admins_list_every_request(
    harness: Harness, actor: AuthenticatedUser
) -> None:
    existing(harness, reference="CR-0001")
    existing(harness, reference="CR-0002", requester_id=OTHER_ENGINEER.id)

    assert harness.service.list_for(actor, PageRequest()).total == 2


# --- update (rules 1-3) ---
def test_owner_can_edit_a_draft(harness: Harness) -> None:
    change = existing(harness)

    detail = harness.service.update(
        ALICE, change.id, ChangeRequestUpdate(title="Add a reset button")
    )

    assert detail.change.title == "Add a reset button"
    assert harness.audit_repo.actions() == ["CR_UPDATED"]
    assert harness.audit_details() == {"changed": ["title"], "reference": "CR-0001"}
    assert harness.uow.commits == 1


def test_unchanged_values_are_not_reported_as_changed(harness: Harness) -> None:
    change = existing(harness, title="Same title")

    harness.service.update(ALICE, change.id, ChangeRequestUpdate(title="Same title"))

    assert harness.audit_details()["changed"] == []


def test_editing_a_rejected_request_returns_it_to_draft(harness: Harness) -> None:
    change = existing(harness, status="rejected", risk_level="high")

    detail = harness.service.update(
        ALICE, change.id, ChangeRequestUpdate(description="Narrower scope this time.")
    )

    assert detail.change.status == ChangeStatus.DRAFT
    assert harness.audit_details()["previous_status"] == "rejected"
    assert detail.actions == ["edit", "submit"]


def test_switching_to_something_else_clears_the_standard_change(
    harness: Harness,
) -> None:
    change = existing(harness, standard_change_id=4)

    harness.service.update(
        ALICE, change.id, ChangeRequestUpdate(standard_change_id=None)
    )

    assert change.standard_change_id is None


def test_only_the_requester_can_edit(harness: Harness) -> None:
    change = existing(harness, requester_id=OTHER_ENGINEER.id)

    with pytest.raises(PermissionDeniedError):
        harness.service.update(ALICE, change.id, ChangeRequestUpdate(title="Mine now"))
    assert harness.uow.commits == 0


@pytest.mark.parametrize(
    "status", ["auto_approved", "pending_review", "approved", "implemented"]
)
def test_only_draft_or_rejected_can_be_edited(harness: Harness, status: str) -> None:
    change = existing(harness, status=status)

    with pytest.raises(ConflictError):
        harness.service.update(ALICE, change.id, ChangeRequestUpdate(title="Too late"))


def test_edit_validates_a_new_planned_date(harness: Harness) -> None:
    change = existing(harness)

    with pytest.raises(ValidationFailedError) as error:
        harness.service.update(
            ALICE, change.id, ChangeRequestUpdate(planned_date=date(2026, 1, 1))
        )

    assert field_errors(error) == {"planned_date"}


def test_edit_validates_a_new_product(harness: Harness) -> None:
    change = existing(harness)

    with pytest.raises(ValidationFailedError) as error:
        harness.service.update(ALICE, change.id, ChangeRequestUpdate(product_id=2))

    assert field_errors(error) == {"product_id"}


# --- submit (US3) ---
def test_matching_request_is_auto_approved(harness: Harness) -> None:
    change = existing(harness, standard_change_id=4)

    detail = harness.service.submit(ALICE, change.id)

    assert detail.change.status == ChangeStatus.AUTO_APPROVED
    assert detail.change.risk_level == "low"
    assert harness.audit_repo.actions() == ["CR_SUBMITTED", "CR_AUTO_APPROVED"]
    assert harness.audit_details() == {
        "reference": "CR-0001",
        "standard_change": "SC-004",
    }
    assert harness.uow.commits == 1  # submit and classification are one transaction
    assert detail.actions == ["implement"]


def test_something_else_is_sent_for_review(harness: Harness) -> None:
    change = existing(harness, standard_change_id=None)

    detail = harness.service.submit(ALICE, change.id)

    assert detail.change.status == ChangeStatus.PENDING_REVIEW
    assert detail.change.risk_level == "high"
    assert harness.audit_repo.actions() == ["CR_SUBMITTED", "CR_SENT_FOR_REVIEW"]
    assert harness.audit_details() == {
        "reference": "CR-0001",
        "reason": "no_standard_change",
    }
    assert detail.actions == []


def test_request_whose_catalogue_entry_was_deactivated_is_sent_for_review(
    harness: Harness,
) -> None:
    change = existing(harness, standard_change_id=7)

    detail = harness.service.submit(ALICE, change.id)

    assert detail.change.status == ChangeStatus.PENDING_REVIEW
    assert harness.audit_details() == {
        "reference": "CR-0001",
        "reason": "standard_change_inactive",
        "standard_change": "SC-007",
    }


def test_risk_level_always_agrees_with_the_standard_change(harness: Harness) -> None:
    """``risk_level`` is denormalised: it must match the classifier's rule."""
    low = existing(harness, reference="CR-0001", standard_change_id=4)
    high = existing(harness, reference="CR-0002", standard_change_id=None)

    harness.service.submit(ALICE, low.id)
    harness.service.submit(ALICE, high.id)

    assert (low.risk_level, high.risk_level) == ("low", "high")


def test_only_the_requester_can_submit(harness: Harness) -> None:
    change = existing(harness, requester_id=OTHER_ENGINEER.id)

    with pytest.raises(PermissionDeniedError):
        harness.service.submit(ALICE, change.id)


@pytest.mark.parametrize(
    "status",
    ["rejected", "auto_approved", "pending_review", "approved", "implemented"],
)
def test_only_drafts_can_be_submitted(harness: Harness, status: str) -> None:
    change = existing(harness, status=status)

    with pytest.raises(ConflictError):
        harness.service.submit(ALICE, change.id)
    assert harness.audit_repo.entries == []


def test_submit_rechecks_the_planned_date(harness: Harness) -> None:
    change = existing(harness, planned_date=TODAY)
    harness.clock.advance(days=1)

    with pytest.raises(ValidationFailedError) as error:
        harness.service.submit(ALICE, change.id)

    assert field_errors(error) == {"planned_date"}
    assert change.status == ChangeStatus.DRAFT


# --- implement ---
@pytest.mark.parametrize("status", ["auto_approved", "approved"])
def test_approved_requests_can_be_marked_implemented(
    harness: Harness, status: str
) -> None:
    change = existing(harness, status=status)

    detail = harness.service.implement(ALICE, change.id)

    assert detail.change.status == ChangeStatus.IMPLEMENTED
    assert harness.audit_repo.actions() == ["CR_IMPLEMENTED"]
    assert detail.actions == []


@pytest.mark.parametrize(
    "status", ["draft", "pending_review", "rejected", "implemented"]
)
def test_unapproved_requests_cannot_be_implemented(
    harness: Harness, status: str
) -> None:
    change = existing(harness, status=status)

    with pytest.raises(ConflictError):
        harness.service.implement(ALICE, change.id)


def test_only_the_requester_can_implement(harness: Harness) -> None:
    change = existing(harness, status="approved", requester_id=OTHER_ENGINEER.id)

    with pytest.raises(PermissionDeniedError):
        harness.service.implement(ALICE, change.id)


# --- the review action (US6, D32) ---
def test_another_reviewer_is_offered_review_of_a_pending_request(
    harness: Harness,
) -> None:
    change = harness.changes.add(make_change_request(status="pending_review"))

    assert harness.service.get_for(BOB, change.id).actions == ["review"]


def test_reviewer_is_not_offered_review_of_their_own_request(
    harness: Harness,
) -> None:
    change = harness.changes.add(
        make_change_request(status="pending_review", requester_id=BOB.id)
    )

    assert harness.service.get_for(BOB, change.id).actions == []


def test_engineers_and_admins_are_not_offered_review(harness: Harness) -> None:
    change = harness.changes.add(make_change_request(status="pending_review"))

    assert harness.service.get_for(ALICE, change.id).actions == []  # requester
    assert harness.service.get_for(EVE, change.id).actions == []


def test_reviewer_can_raise_a_request(harness: Harness) -> None:
    detail = harness.service.create(BOB, new_request())

    assert detail.change.requester_id == BOB.id
    assert detail.actions == ["edit", "submit"]


# --- reference numbering under concurrency --------------------------------------
def clash_on_add(harness: Harness, monkeypatch: pytest.MonkeyPatch, times: int):
    """The first ``times`` saves find a rival already took that reference."""
    real_add = harness.changes.add
    clashes = iter(range(times))

    def add(entity):
        if next(clashes, None) is None:
            return real_add(entity)
        real_add(make_change_request(reference=entity.reference))  # the rival
        raise DuplicateError("taken")

    monkeypatch.setattr(harness.changes, "add", add)


def test_create_takes_the_next_reference_if_a_rival_got_there_first(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing(harness, reference="CR-0012")
    clash_on_add(harness, monkeypatch, times=1)

    detail = harness.service.create(ALICE, new_request())

    assert detail.change.reference == "CR-0014"  # CR-0013 went to the rival
    assert harness.audit_details() == {"reference": "CR-0014"}
    assert harness.uow.commits == 1


def test_create_gives_up_after_three_clashes(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    clash_on_add(harness, monkeypatch, times=3)

    with pytest.raises(DuplicateError):  # a 409, so the user can try again
        harness.service.create(ALICE, new_request())

    assert harness.audit_repo.entries == []
    assert harness.uow.commits == 0
