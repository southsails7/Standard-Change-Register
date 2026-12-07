"""Unit tests for ReviewService and ReviewCreate: business rules 5-7 and
US5/US6, using in-memory fakes (no database, no Flask)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.auth.identity import AuthenticatedUser
from app.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models.enums import ReviewDecision, Role
from app.repositories.pagination import PageRequest
from app.schemas.reviews import ReviewCreate
from app.services.audit_service import AuditService
from app.services.review_service import ReviewService
from tests.fakes import (
    FakeAuditRepository,
    FakeChangeRequestRepository,
    FakeReviewRepository,
    FakeUnitOfWork,
    FixedClock,
    make_change_request,
)

ALICE = AuthenticatedUser(1, "Alice W", "alice.w@example.test", Role.ENGINEER)
BOB = AuthenticatedUser(2, "Bob W", "bob.w@example.test", Role.REVIEWER)
CHARLIE = AuthenticatedUser(5, "Charlie W", "charlie.w@example.test", Role.REVIEWER)

APPROVE = ReviewCreate(decision=ReviewDecision.APPROVED)
REJECT = ReviewCreate(
    decision=ReviewDecision.REJECTED, comment="Scope the role to one bucket."
)


@dataclass
class Harness:
    service: ReviewService
    changes: FakeChangeRequestRepository
    reviews: FakeReviewRepository
    audit_repo: FakeAuditRepository
    uow: FakeUnitOfWork
    clock: FixedClock

    def audit_details(self, index: int = -1) -> dict[str, object]:
        return json.loads(self.audit_repo.entries[index].details)


@pytest.fixture
def harness() -> Harness:
    clock = FixedClock()  # 7 December 2026, 12:00 UTC
    changes = FakeChangeRequestRepository()
    reviews = FakeReviewRepository()
    audit_repo = FakeAuditRepository()
    uow = FakeUnitOfWork()
    service = ReviewService(
        changes, reviews, AuditService(audit_repo, clock), uow, clock
    )
    return Harness(service, changes, reviews, audit_repo, uow, clock)


def pending(harness: Harness, **overrides: object):
    """Add a pending request raised by Alice (unless overridden)."""
    values: dict[str, object] = {
        "status": "pending_review",
        "risk_level": "high",
        "created_at": datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return harness.changes.add(make_change_request(**values))


# --- queue (US5) ---
def test_queue_lists_only_pending_requests_oldest_first(harness: Harness) -> None:
    older = pending(harness, reference="CR-0001")
    harness.changes.add(make_change_request(reference="CR-0002", status="draft"))
    newer = pending(harness, reference="CR-0003")

    page = harness.service.queue(BOB, PageRequest())

    assert [item.change for item in page.items] == [older, newer]
    assert page.total == 2


def test_queue_counts_days_waiting_in_uk_dates(harness: Harness) -> None:
    # 23:30 UTC on 30 November is 30 November in London (GMT in winter).
    pending(harness, created_at=datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc))

    (item,) = harness.service.queue(BOB, PageRequest()).items

    assert item.days_waiting == 7


def test_queue_marks_the_reviewers_own_requests(harness: Harness) -> None:
    pending(harness, reference="CR-0001", requester_id=ALICE.id)
    pending(harness, reference="CR-0002", requester_id=BOB.id)

    items = harness.service.queue(BOB, PageRequest()).items

    assert [item.can_review for item in items] == [True, False]


# --- decisions (US6) ---
def test_approving_records_the_review_and_audit_row(harness: Harness) -> None:
    change = pending(harness)

    review = harness.service.decide(BOB, change.id, APPROVE)

    assert change.status == "approved"
    assert change.updated_at == harness.clock.now()
    assert review.reviewer_id == BOB.id
    assert review.decision == "approved"
    assert review.comment is None
    assert review.decided_at == harness.clock.now()
    assert harness.audit_repo.actions() == ["CR_APPROVED"]
    assert harness.audit_details() == {"reference": "CR-0001"}
    assert harness.uow.commits == 1


def test_rejecting_keeps_the_comment(harness: Harness) -> None:
    change = pending(harness)

    review = harness.service.decide(BOB, change.id, REJECT)

    assert change.status == "rejected"
    assert review.comment == "Scope the role to one bucket."
    assert harness.audit_repo.actions() == ["CR_REJECTED"]
    assert harness.audit_details()["comment"] == "Scope the role to one bucket."


def test_reviewer_cannot_review_their_own_request(harness: Harness) -> None:
    change = pending(harness, requester_id=BOB.id)

    with pytest.raises(PermissionDeniedError, match="your own change request"):
        harness.service.decide(BOB, change.id, APPROVE)

    assert change.status == "pending_review"
    assert harness.reviews.rows == {}
    # The attempt itself is audited and committed (rule 5).
    assert harness.audit_repo.actions() == ["REVIEW_BLOCKED"]
    assert harness.audit_details() == {"reference": "CR-0001", "reason": "own_request"}
    assert harness.uow.commits == 1


def test_another_reviewer_can_review_a_reviewers_request(harness: Harness) -> None:
    change = pending(harness, requester_id=BOB.id)

    harness.service.decide(CHARLIE, change.id, APPROVE)

    assert change.status == "approved"


@pytest.mark.parametrize(
    "status", ["draft", "auto_approved", "approved", "rejected", "implemented"]
)
def test_only_pending_requests_can_be_reviewed(harness: Harness, status: str) -> None:
    change = pending(harness, status=status)

    with pytest.raises(ConflictError, match="cannot be reviewed because"):
        harness.service.decide(BOB, change.id, APPROVE)

    assert harness.audit_repo.entries == []
    assert harness.uow.commits == 0


def test_a_second_concurrent_decision_is_refused(harness: Harness) -> None:
    change = pending(harness)
    harness.changes.lose_race = True  # another reviewer decided first

    with pytest.raises(ConflictError, match="already been reviewed"):
        harness.service.decide(BOB, change.id, REJECT)

    assert harness.reviews.rows == {}
    assert harness.audit_repo.entries == []
    assert harness.uow.commits == 0
    assert harness.uow.rollbacks == 1


def test_unknown_request_is_not_found(harness: Harness) -> None:
    with pytest.raises(NotFoundError):
        harness.service.decide(BOB, 999, APPROVE)


# --- ReviewCreate (rule 6) ---
def test_comment_is_optional_to_approve() -> None:
    assert ReviewCreate(decision="approved").comment is None


@pytest.mark.parametrize("comment", [None, "", "   "])
def test_comment_is_required_to_reject(comment: str | None) -> None:
    with pytest.raises(ValidationError) as error:
        ReviewCreate(decision="rejected", comment=comment)

    (problem,) = error.value.errors()
    assert problem["loc"] == ("comment",)
    assert "explaining why you are rejecting" in problem["msg"]


@pytest.mark.parametrize("comment", ["Too short", "x" * 1001])
def test_comment_length_is_checked(comment: str) -> None:
    with pytest.raises(ValidationError):
        ReviewCreate(decision="approved", comment=comment)


def test_comment_is_trimmed() -> None:
    review = ReviewCreate(decision="rejected", comment="  Needs a rollback plan.  ")

    assert review.comment == "Needs a rollback plan."


def test_decision_must_be_approve_or_reject() -> None:
    with pytest.raises(ValidationError):
        ReviewCreate(decision="maybe")
