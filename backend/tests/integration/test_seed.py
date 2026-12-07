"""Integration tests for the demo data seed."""

from __future__ import annotations

from collections import Counter

from flask import Flask
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.container import get_services
from app.models import (
    AuditLog,
    ChangeRequest,
    Product,
    Review,
    StandardChange,
    User,
)
from app.models.enums import ChangeStatus, RiskLevel


def test_seed_creates_the_expected_amounts(session: Session) -> None:
    assert session.query(User).count() == 4
    assert session.query(Product).count() == 3
    assert session.query(StandardChange).filter_by(is_active=True).count() == 6
    assert session.query(StandardChange).filter_by(is_active=False).count() == 1
    assert session.query(ChangeRequest).count() == 13


def test_seed_users_cover_every_role_with_hashed_passwords(session: Session) -> None:
    users = session.scalars(select(User)).all()

    assert Counter(u.role for u in users) == {"engineer": 1, "reviewer": 2, "admin": 1}
    assert all(u.email.endswith("@standardchangeregister.com") for u in users)
    assert all(u.password_hash.startswith("scrypt:") for u in users)


def test_seed_covers_every_stable_status(session: Session) -> None:
    statuses = set(session.scalars(select(ChangeRequest.status)))

    # "submitted" is transient, so it is never stored.
    expected = {s.value for s in ChangeStatus} - {ChangeStatus.SUBMITTED.value}
    assert statuses == expected


def test_seed_references_and_codes_use_the_agreed_formats(session: Session) -> None:
    references = sorted(session.scalars(select(ChangeRequest.reference)))
    codes = sorted(session.scalars(select(StandardChange.code)))

    assert references[0] == "CR-0001" and references[-1] == "CR-0013"
    assert codes == [f"SC-{n:03d}" for n in range(1, 8)]


def test_seed_risk_level_matches_standard_change(session: Session) -> None:
    """risk_level is denormalised; it must agree with standard_change_id."""
    for change in session.scalars(select(ChangeRequest)):
        if change.status == ChangeStatus.DRAFT:
            assert change.risk_level is None
        elif change.standard_change is not None and change.standard_change.is_active:
            assert change.risk_level == RiskLevel.LOW
        else:
            assert change.risk_level == RiskLevel.HIGH


def test_seed_reviews_match_reviewed_requests(session: Session) -> None:
    for review in session.scalars(select(Review)):
        if review.decision == "rejected":
            assert review.change_request.status == ChangeStatus.REJECTED
            assert review.comment and len(review.comment) >= 10
    rejected = session.query(ChangeRequest).filter_by(status="rejected").count()
    assert session.query(Review).filter_by(decision="rejected").count() == rejected


def test_seed_writes_an_audit_trail(session: Session) -> None:
    actions = set(session.scalars(select(AuditLog.action)))

    assert {
        "PRODUCT_CREATED",
        "SC_CREATED",
        "SC_DEACTIVATED",
        "CR_CREATED",
        "CR_SUBMITTED",
        "CR_AUTO_APPROVED",
        "CR_SENT_FOR_REVIEW",
        "CR_APPROVED",
        "CR_REJECTED",
        "CR_IMPLEMENTED",
        "LOGIN_SUCCESS",
        "LOGIN_FAILED",
    } <= actions


def test_seed_does_nothing_when_data_exists(app: Flask, session: Session) -> None:
    before = session.scalar(select(func.count()).select_from(AuditLog))

    with app.app_context():
        assert get_services().seed.run() is False

    assert session.scalar(select(func.count()).select_from(AuditLog)) == before


def test_seed_gives_charlie_a_request_raised_by_another_reviewer(
    session: Session,
) -> None:
    """Bob raised CR-0013, so only Charlie can review it (rule 5, D32)."""
    bobs = session.scalars(
        select(ChangeRequest).where(ChangeRequest.reference == "CR-0013")
    ).one()
    reviewers = set(session.scalars(select(Review.reviewer_id)))

    assert bobs.requester.name == "Bob W"
    assert bobs.status == ChangeStatus.PENDING_REVIEW
    assert {u.name for u in session.scalars(select(User)) if u.id in reviewers} == {
        "Bob W",
        "Charlie W",
    }
