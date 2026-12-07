"""Integration tests for the review queue and decisions (US5, US6) through the
real stack, plus a genuine two-session race on SQLite (rule 7)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from flask import Flask
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Database
from app.models import AuditLog, ChangeRequest, Review
from app.models.enums import ChangeStatus
from app.repositories.change_request_repository import (
    SqlAlchemyChangeRequestRepository,
)
from tests.helpers import ADMIN, ENGINEER, REVIEWER, REVIEWER2, ApiClient

QUEUE = "/api/reviews/queue"
#: Seeded pending requests: three raised by Alice, and CR-0013 raised by Bob.
ALICES_PENDING = ("CR-0009", "CR-0010", "CR-0011")
BOBS_REQUEST = "CR-0013"


def reviews_url(change_id: int) -> str:
    return f"/api/change-requests/{change_id}/reviews"


def by_reference(session: Session, reference: str) -> ChangeRequest:
    return session.scalars(
        select(ChangeRequest).where(ChangeRequest.reference == reference)
    ).one()


def latest_audit(session: Session, change_id: int) -> AuditLog:
    return session.scalars(
        select(AuditLog)
        .where(AuditLog.change_request_id == change_id)
        .order_by(AuditLog.id.desc())
    ).first()


# --- roles (rule 4) ---
@pytest.mark.parametrize("account", [ENGINEER, ADMIN])
def test_only_reviewers_see_the_queue(api: ApiClient, account) -> None:
    api.login(account)

    assert api.get(QUEUE).status_code == 403


@pytest.mark.parametrize("account", [ENGINEER, ADMIN])
def test_only_reviewers_can_decide(api: ApiClient, session: Session, account) -> None:
    change = by_reference(session, ALICES_PENDING[0])
    api.login(account)

    response = api.post(reviews_url(change.id), {"decision": "approved"})

    assert response.status_code == 403


def test_queue_and_decisions_require_sign_in(api: ApiClient) -> None:
    assert api.get(QUEUE).status_code == 401
    assert api.post(reviews_url(9), {"decision": "approved"}).status_code == 401


# --- queue (US5) ---
def test_queue_lists_pending_requests_oldest_first(api: ApiClient) -> None:
    api.login(REVIEWER)

    data = api.get(QUEUE).get_json()

    references = [item["reference"] for item in data["items"]]
    # Seeded 4, 3, 2 and 1 days ago respectively.
    assert references == ["CR-0009", BOBS_REQUEST, "CR-0010", "CR-0011"]
    assert {item["status"] for item in data["items"]} == {"pending_review"}
    assert [item["days_waiting"] for item in data["items"]] == [4, 3, 2, 1]
    assert data["total"] == 4


def test_queue_marks_the_reviewers_own_request(api: ApiClient) -> None:
    api.login(REVIEWER)
    bob = {i["reference"]: i["can_review"] for i in api.get(QUEUE).get_json()["items"]}
    api.login(REVIEWER2)
    charlie = {
        i["reference"]: i["can_review"] for i in api.get(QUEUE).get_json()["items"]
    }

    assert bob[BOBS_REQUEST] is False
    assert all(bob[reference] for reference in ALICES_PENDING)
    assert all(charlie.values())


def test_queue_is_paginated(api: ApiClient) -> None:
    api.login(REVIEWER)

    data = api.get(f"{QUEUE}?page=2&page_size=3").get_json()

    assert [item["reference"] for item in data["items"]] == ["CR-0011"]
    assert data["pages"] == 2


# --- decisions (US6) ---
def test_reviewer_approves_a_request(api: ApiClient, session: Session) -> None:
    change = by_reference(session, "CR-0009")
    api.login(REVIEWER)

    response = api.post(reviews_url(change.id), {"decision": "approved"})

    assert response.status_code == 201
    data = response.get_json()
    assert data["status"] == "approved"
    assert data["reviews"][0]["decision"] == "approved"
    assert data["reviews"][0]["reviewer"]["name"] == "Bob W"
    assert data["actions"] == []
    audit = latest_audit(session, change.id)
    assert audit.action == "CR_APPROVED"
    assert json.loads(audit.details) == {"reference": "CR-0009"}
    assert "CR-0009" not in [i["reference"] for i in api.get(QUEUE).get_json()["items"]]


def test_reviewer_rejects_with_a_comment(api: ApiClient, session: Session) -> None:
    change = by_reference(session, "CR-0010")
    api.login(REVIEWER)

    response = api.post(
        reviews_url(change.id),
        {"decision": "rejected", "comment": "Use the internal load balancer."},
    )

    assert response.status_code == 201
    assert response.get_json()["status"] == "rejected"
    review = session.scalars(
        select(Review).where(Review.change_request_id == change.id)
    ).one()
    assert review.comment == "Use the internal load balancer."
    assert latest_audit(session, change.id).action == "CR_REJECTED"


def test_the_requester_can_edit_after_a_rejection(
    api: ApiClient, session: Session
) -> None:
    change = by_reference(session, "CR-0010")
    api.login(REVIEWER)
    api.post(
        reviews_url(change.id),
        {"decision": "rejected", "comment": "Use the internal load balancer."},
    )
    api.login(ENGINEER)

    actions = api.get(f"/api/change-requests/{change.id}").get_json()["actions"]

    assert actions == ["edit"]


def test_rejecting_without_a_comment_is_422(api: ApiClient, session: Session) -> None:
    change = by_reference(session, "CR-0011")
    api.login(REVIEWER)

    response = api.post(reviews_url(change.id), {"decision": "rejected"})

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {
        "comment": "Enter a comment explaining why you are rejecting it"
    }
    assert session.get(ChangeRequest, change.id).status == "pending_review"


def test_a_short_comment_is_422(api: ApiClient, session: Session) -> None:
    change = by_reference(session, "CR-0011")
    api.login(REVIEWER)

    response = api.post(
        reviews_url(change.id), {"decision": "approved", "comment": "Fine"}
    )

    assert response.get_json()["error"]["fields"] == {
        "comment": "Comment must be at least 10 characters"
    }


def test_reviewing_your_own_request_is_403_and_audited(
    api: ApiClient, session: Session
) -> None:
    change = by_reference(session, BOBS_REQUEST)
    api.login(REVIEWER)

    response = api.post(reviews_url(change.id), {"decision": "approved"})

    assert response.status_code == 403
    assert "cannot review your own" in response.get_json()["error"]["message"]
    audit = latest_audit(session, change.id)
    assert audit.action == "REVIEW_BLOCKED"
    assert json.loads(audit.details)["reason"] == "own_request"
    assert session.get(ChangeRequest, change.id).status == "pending_review"


def test_a_second_reviewer_decides_bobs_request(
    api: ApiClient, session: Session
) -> None:
    change = by_reference(session, BOBS_REQUEST)
    api.login(REVIEWER2)

    response = api.post(reviews_url(change.id), {"decision": "approved"})

    assert response.status_code == 201
    assert response.get_json()["reviews"][0]["reviewer"]["name"] == "Charlie W"


def test_a_decided_request_cannot_be_reviewed_again(
    api: ApiClient, session: Session
) -> None:
    change = by_reference(session, "CR-0009")
    api.login(REVIEWER)
    api.post(reviews_url(change.id), {"decision": "approved"})
    api.login(REVIEWER2)

    response = api.post(reviews_url(change.id), {"decision": "approved"})

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "CR-0009 cannot be reviewed because it is approved."
    )


def test_unknown_request_is_404(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert api.post(reviews_url(9999), {"decision": "approved"}).status_code == 404


def test_detail_offers_review_to_another_reviewer(
    api: ApiClient, session: Session
) -> None:
    change = by_reference(session, BOBS_REQUEST)
    url = f"/api/change-requests/{change.id}"

    api.login(REVIEWER)
    assert api.get(url).get_json()["actions"] == []
    api.login(REVIEWER2)
    assert api.get(url).get_json()["actions"] == ["review"]


# --- concurrency (rule 7) ---
def test_only_one_of_two_concurrent_decisions_wins(app: Flask) -> None:
    """Two sessions load the same pending request; both try to decide it.

    The status check is part of the UPDATE, so the second update matches no
    rows even though its session still thinks the request is pending.
    """
    engine = app.extensions[Database.EXTENSION_KEY].engine
    now = datetime.now(timezone.utc)
    with Session(engine) as first, Session(engine) as second:
        repo_a = SqlAlchemyChangeRequestRepository(lambda: first)
        repo_b = SqlAlchemyChangeRequestRepository(lambda: second)
        reference = ChangeRequest.reference == "CR-0011"
        change_a = first.scalars(select(ChangeRequest).where(reference)).one()
        change_b = second.scalars(select(ChangeRequest).where(reference)).one()
        second.commit()  # end b's read transaction so a can write
        assert change_b.status == "pending_review"

        won = repo_a.move_if_status(
            change_a, ChangeStatus.PENDING_REVIEW, ChangeStatus.APPROVED, now
        )
        first.commit()
        lost = repo_b.move_if_status(
            change_b, ChangeStatus.PENDING_REVIEW, ChangeStatus.REJECTED, now
        )
        second.rollback()

    assert (won, lost) == (True, False)
    with Session(engine) as check:
        assert check.scalars(select(ChangeRequest.status).where(reference)).one() == (
            "approved"
        )
